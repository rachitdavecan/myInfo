package com.ps3remote.app;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.util.AttributeSet;
import android.view.MotionEvent;
import android.view.View;

/** Laptop-style touchpad: drag = move, tap = click, two-finger drag = scroll. */
public class TouchpadView extends View {
    private static final float SPEED = 1.6f;

    private float lastX, lastY, startX, startY, accX, accY, accWheel;
    private long downTime;
    private boolean twoFinger;
    private final Paint text = new Paint(Paint.ANTI_ALIAS_FLAG);

    public TouchpadView(Context c, AttributeSet a) {
        super(c, a);
        text.setColor(0x66FFFFFF);
        text.setTextAlign(Paint.Align.CENTER);
        text.setTextSize(14 * getResources().getDisplayMetrics().scaledDensity);
    }

    @Override protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        canvas.drawText("Drag to move  ·  Tap to click  ·  2 fingers to scroll",
                getWidth() / 2f, getHeight() / 2f, text);
    }

    @Override public boolean onTouchEvent(MotionEvent e) {
        HidManager hid = HidManager.get(getContext());
        switch (e.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
                lastX = startX = e.getX();
                lastY = startY = e.getY();
                downTime = e.getEventTime();
                twoFinger = false;
                accX = accY = accWheel = 0;
                return true;
            case MotionEvent.ACTION_POINTER_DOWN:
                twoFinger = true;
                lastY = e.getY(0);
                return true;
            case MotionEvent.ACTION_MOVE:
                float x = e.getX(0), y = e.getY(0);
                if (twoFinger) {
                    accWheel += (lastY - y) / 25f;
                    int w = (int) accWheel;
                    if (w != 0) { hid.mouseMove(0, 0, w); accWheel -= w; }
                } else {
                    accX += (x - lastX) * SPEED;
                    accY += (y - lastY) * SPEED;
                    int dx = (int) accX, dy = (int) accY;
                    if (dx != 0 || dy != 0) { hid.mouseMove(dx, dy, 0); accX -= dx; accY -= dy; }
                }
                lastX = x;
                lastY = y;
                return true;
            case MotionEvent.ACTION_UP:
                boolean shortTap = e.getEventTime() - downTime < 200
                        && Math.abs(e.getX() - startX) < 20 && Math.abs(e.getY() - startY) < 20;
                if (shortTap && !twoFinger) hid.click(1);
                performClick();
                return true;
        }
        return super.onTouchEvent(e);
    }

    @Override public boolean performClick() { return super.performClick(); }
}
