package com.faceclaw.arabic.diagnostic;

import android.app.Instrumentation;
import android.os.Bundle;
import android.content.Context;
import android.app.Activity;
import com.faceclaw.app.FontFileRenderer;
import java.io.*;
import java.util.Arrays;

public final class ArabicRasterTest extends Instrumentation {
    @Override public void onCreate(Bundle args) { super.onCreate(args); start(); }
    private static void require(boolean b,String message) { if(!b) throw new AssertionError(message); }
    private static int u16(byte[] b,int i) { return (b[i]&255)|((b[i+1]&255)<<8); }
    private byte[] render(String file,String text,float size) {
        byte[] bytes=FontFileRenderer.renderUiLine(file,text,size,1.0);
        require(bytes.length>=6,"empty packet: "+text);
        int top=(short)u16(bytes,0),w=u16(bytes,2),h=u16(bytes,4);
        require(top>=-256&&top<=0&&w>0&&w<=2048&&h>0&&h<=256&&bytes.length==6+w*h,"invalid packet: "+text);
        int ink=0;
        for(int i=6;i<bytes.length;i++) if((bytes[i]&255)>=9) ink++;
        require(ink>0,"empty ink: "+text);
        require(Arrays.equals(bytes,FontFileRenderer.renderUiLine(file,text,size,1.0)),"non-deterministic raster: "+text);
        return bytes;
    }
    @Override public void onStart() {
        Bundle out=new Bundle();
        try {
            Context c=getTargetContext();
            File font=new File(c.getCacheDir(),"Amiri-Regular.ttf");
            try(InputStream in=c.getAssets().open("Amiri-Regular.ttf"); OutputStream f=new FileOutputStream(font)) {
                byte[] buf=new byte[8192];int n;while((n=in.read(buf))!=-1) f.write(buf,0,n);
            }
            String path=font.getAbsolutePath();
            require(FontFileRenderer.canLoadFont(path),"font loading");
            String[] samples={"السلام عليكم","بِسْمِ اللَّهِ الرَّحْمَنِ الرَّحِيمِ","مرحبا Faceclaw 123","لا لأ لإ لآ","اللغة العربية ١٢٣"};
            for(float size:new float[]{12f,16f,24f}) for(String sample:samples) {
                byte[] data=render(path,sample,size);
                try(FileOutputStream f=c.openFileOutput("raster-"+(int)size+"-"+Arrays.asList(samples).indexOf(sample)+".pgm",0)) {
                    f.write(("P5\n"+u16(data,2)+" "+u16(data,4)+"\n255\n").getBytes(java.nio.charset.StandardCharsets.US_ASCII));
                    f.write(data,6,data.length-6);
                }
            }
            require(!Arrays.equals(render(path,"بسم",24),render(path,"بِسْمِ",24)),"diacritics unchanged");
            require(FontFileRenderer.renderUiLine(path,"مرحبا\nالعالم",16,1.0).length==0,"multiline rejected");
            require(FontFileRenderer.renderUiLine(path,"",16,1.0).length==0,"empty rejected");
            out.putString("stream","ARABIC_NATIVE_RASTER_VERIFIED samples=15\n");
            finish(Activity.RESULT_OK,out);
        } catch(Throwable e) {
            out.putString("stream",android.util.Log.getStackTraceString(e));
            finish(Activity.RESULT_CANCELED,out);
        }
    }
}
