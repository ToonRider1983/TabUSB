package local.toonprgmr.tabusb;

import android.app.Activity;
import android.os.Bundle;
import android.media.MediaCodec;
import android.media.MediaFormat;
import android.net.LocalSocket;
import android.net.LocalSocketAddress;
import android.view.*;
import android.util.Log;
import java.io.*;
import java.nio.ByteBuffer;
import java.util.concurrent.*;

public class Viewer extends Activity implements SurfaceHolder.Callback {
    private final LocalSocket socket = new LocalSocket();
    private final ExecutorService events = Executors.newSingleThreadExecutor();
    private volatile DataOutputStream out;
    private volatile boolean closed, ready;
    private int active = -1;

    @Override public void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        getWindow().setDecorFitsSystemWindows(false);
        SurfaceView view = new SurfaceView(this);
        view.getHolder().addCallback(this);
        view.setOnTouchListener(this::touch);
        setContentView(view);
        WindowInsetsController ic = getWindow().getInsetsController();
        ic.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
        ic.hide(WindowInsets.Type.systemBars());
    }
    private boolean touch(View view, MotionEvent e) {
        if (!ready || closed) return true;
        int a=e.getActionMasked(), i=e.getActionIndex();
        int action;
        if (a==MotionEvent.ACTION_DOWN) {
            active=e.getPointerId(i); action=1;
        } else if (a==MotionEvent.ACTION_MOVE && active>=0) {
            i=e.findPointerIndex(active);
            if (i<0) return true;
            action=2;
        } else if (a==MotionEvent.ACTION_CANCEL || ((a==MotionEvent.ACTION_UP ||
                   a==MotionEvent.ACTION_POINTER_UP) && e.getPointerId(i)==active)) {
            active=-1; action=3;
        } else return true;
        int x=(int)(65535*e.getX(i)/view.getWidth()), y=(int)(65535*e.getY(i)/view.getHeight());
        if (!events.isShutdown()) events.execute(() -> {
            try {
                out.writeByte(action);
                out.writeShort(Math.min(65535, Math.max(0,x)));
                out.writeShort(Math.min(65535, Math.max(0,y)));
                out.flush();
            } catch (IOException ignored) {}
        });
        return true;
    }
    private void closeStream() {
        closed=true;
        events.shutdownNow();
        try {socket.close();} catch (IOException ignored) {}
    }
    @Override public void onStop() { closeStream(); super.onStop(); finish(); }
    @Override public void surfaceDestroyed(SurfaceHolder h) { closeStream(); }
    @Override public void surfaceChanged(SurfaceHolder h,int f,int w,int ht) {}
    @Override public void surfaceCreated(SurfaceHolder h) {
        new Thread(() -> play(h.getSurface()),"TabUSB receiver").start();
    }
    private void play(Surface surface) {
        MediaCodec codec=null;
        try {
            String name=getIntent().getStringExtra("socket");
            String token=getIntent().getStringExtra("ticket");
            if (name==null || !name.matches("tabusb_[a-f0-9]{24}") || token==null || token.length()!=48) return;
            socket.connect(new LocalSocketAddress(name,LocalSocketAddress.Namespace.ABSTRACT));
            out=new DataOutputStream(new BufferedOutputStream(socket.getOutputStream()));
            out.writeBytes(token);
            out.flush();
            DataInputStream input=new DataInputStream(new BufferedInputStream(socket.getInputStream(),131072));
            int w=input.readInt(), height=input.readInt();
            if (w<1 || height<1 || height>1440 || w>2304) return;
            MediaFormat fmt=MediaFormat.createVideoFormat("video/avc",w,height);
            fmt.setInteger(MediaFormat.KEY_MAX_INPUT_SIZE,2*1024*1024);
            fmt.setInteger(MediaFormat.KEY_LOW_LATENCY,1);
            codec=MediaCodec.createDecoderByType("video/avc");
            Log.i("TabUSB","Decoder "+codec.getName()+" at "+w+"x"+height);
            codec.configure(fmt,surface,null,0);
            codec.start();
            final MediaCodec dec=codec;
            Thread render=new Thread(() -> {
                MediaCodec.BufferInfo info=new MediaCodec.BufferInfo();
                int frames=0;
                try {
                    while (!closed) {
                        int slot=dec.dequeueOutputBuffer(info,50000);
                        if (slot>=0) {
                            dec.releaseOutputBuffer(slot,true);
                            ready=true;
                            if (++frames==1 || frames%300==0) Log.i("TabUSB","Rendered "+frames);
                        }
                    }
                } catch (Exception ex) {
                    if (!closed) {Log.e("TabUSB","Render",ex); closeStream();}
                }
            },"TabUSB display");
            render.start();
            try {
                byte[] data=new byte[2*1024*1024];
                boolean first=true;
                while (!closed) {
                    int len=input.readInt();
                    if (len<1 || len>data.length) throw new IOException("Frame length");
                    input.readFully(data,0,len);
                    if (first) {
                        // Supply SPS and PPS as codec-specific data before the first IDR.
                        ByteArrayOutputStream csd=new ByteArrayOutputStream();
                        for (int k=0;k<len-4;k++) {
                            if (data[k]!=0 || data[k+1]!=0 || data[k+2]!=0 || data[k+3]!=1) continue;
                            int type=data[k+4]&31;
                            if (type==7 || type==8) {
                                int j=k+5;
                                while(j<len-4 && !(data[j]==0 && data[j+1]==0 && data[j+2]==0 && data[j+3]==1)) j++;
                                csd.write(data,k,j-k);
                            }
                        }
                        if (csd.size()>0) submit(dec,csd.toByteArray(),csd.size(),MediaCodec.BUFFER_FLAG_CODEC_CONFIG);
                        first=false;
                    }
                    submit(dec,data,len,0);
                }
            } finally {
                closeStream();
                render.join(500);
            }
        } catch (EOFException ignored) {
        } catch (Exception ex) {
            Log.e("TabUSB","Receiver",ex);
        } finally {
            closeStream();
            if (codec!=null) codec.release();
            runOnUiThread(this::finish);
        }
    }
    private void submit(MediaCodec c,byte[] data,int n,int flags) throws IOException {
        int id=c.dequeueInputBuffer(2500000);
        if (id<0) throw new IOException("Decoder stalled");
        ByteBuffer b=c.getInputBuffer(id);
        b.clear();
        b.put(data,0,n);
        c.queueInputBuffer(id,0,n,System.nanoTime()/1000,flags);
    }
}
