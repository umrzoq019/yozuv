package uz.yozuv.keyboard;

import android.content.Context;
import android.content.res.Configuration;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.os.Handler;
import android.os.Looper;
import android.view.HapticFeedbackConstants;
import android.view.MotionEvent;
import android.view.View;

import java.util.ArrayList;
import java.util.List;

/** Draws the keys and reports presses. Layouts: Latin (new alphabet), Cyrillic, symbols. */
final class KeyboardView extends View {
    static final String SHIFT = "⇧", DEL = "⌫", ENTER = "⏎", SPACE = " ", MODE = "?123", ABC = "ABC", LANG_CYR = "Кир", LANG_LAT = "Lot";

    interface Listener { void onKey(String key); void onLongSpace(); }

    private static final String[][] LATIN = {
        {"ö", "ğ", "ş", "ç", "ʼ"},
        {"q", "w", "e", "r", "t", "y", "u", "i", "o", "p"},
        {"a", "s", "d", "f", "g", "h", "j", "k", "l"},
        {SHIFT, "z", "x", "c", "v", "b", "n", "m", DEL},
        {MODE, LANG_CYR, ",", SPACE, ".", ENTER},
    };
    private static final String[][] CYRILLIC = {
        {"ў", "қ", "ғ", "ҳ", "ъ"},
        {"й", "ц", "у", "к", "е", "н", "г", "ш", "щ", "з", "х"},
        {"ф", "ы", "в", "а", "п", "р", "о", "л", "д", "ж", "э"},
        {SHIFT, "я", "ч", "с", "м", "и", "т", "ь", "б", "ю", DEL},
        {MODE, LANG_LAT, ",", SPACE, ".", ENTER},
    };
    private static final String[][] SYMBOLS = {
        {"1", "2", "3", "4", "5", "6", "7", "8", "9", "0"},
        {"@", "#", "%", "&", "-", "+", "(", ")", "/", "="},
        {"*", "\"", "'", ":", ";", "!", "?", "«", "»", "_"},
        {"$", "€", "—", "…", "<", ">", "[", "]", DEL},
        {ABC, LANG_CYR, ",", SPACE, ".", ENTER},
    };

    private static final class Key {
        final String label; final RectF rect = new RectF(); final boolean special;
        Key(String label) { this.label = label; this.special = label.length() > 1 && !label.equals("ʼ"); }
    }

    private final List<Key> keys = new ArrayList<>();
    private final Paint keyPaint = new Paint(Paint.ANTI_ALIAS_FLAG), textPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Handler repeat = new Handler(Looper.getMainLooper());
    private Listener listener;
    private String[][] layout = LATIN;
    private boolean cyrillic, symbols;
    private int shift;            // 0 off, 1 next letter, 2 caps lock
    private Key pressed;
    private boolean vibrate = true;
    private final float dp;

    KeyboardView(Context c) {
        super(c);
        dp = c.getResources().getDisplayMetrics().density;
        textPaint.setTextAlign(Paint.Align.CENTER);
        textPaint.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.NORMAL));
    }

    void setListener(Listener l) { listener = l; }
    void setVibrate(boolean v) { vibrate = v; }
    int shift() { return shift; }
    boolean cyrillic() { return cyrillic; }

    void setShift(int s) { shift = s; invalidate(); }
    void toggleSymbols() { symbols = !symbols; relayout(); }
    void toggleScript() { cyrillic = !cyrillic; symbols = false; relayout(); }

    private void relayout() {
        layout = symbols ? SYMBOLS : (cyrillic ? CYRILLIC : LATIN);
        keys.clear();
        requestLayout();
        layoutKeys(getWidth());
        invalidate();
    }

    private boolean dark() {
        return (getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
    }

    @Override protected void onMeasure(int w, int h) {
        int width = MeasureSpec.getSize(w);
        setMeasuredDimension(width, (int) (layout.length * 52 * dp + 10 * dp));
    }

    @Override protected void onSizeChanged(int w, int h, int ow, int oh) { layoutKeys(w); }

    private float weight(String label) {
        if (label.equals(SPACE)) return 4.5f;
        if (label.equals(SHIFT) || label.equals(DEL)) return 1.5f;
        if (label.equals(ENTER) || label.equals(MODE) || label.equals(ABC)) return 1.5f;
        return 1f;
    }

    private void layoutKeys(int width) {
        keys.clear();
        if (width == 0) return;
        float rowH = 52 * dp, pad = 3 * dp, top = 5 * dp;
        int maxKeys = 0;
        for (String[] row : layout) maxKeys = Math.max(maxKeys, row.length);
        for (int r = 0; r < layout.length; r++) {
            String[] row = layout[r];
            float total = 0;
            for (String k : row) total += weight(k);
            boolean topRow = r == 0 && !symbols;                 // the new-letter row spreads over the width
            float unit = topRow ? width / total : Math.min(width / total, width / (float) maxKeys);
            float x = (width - unit * total) / 2;
            for (String k : row) {
                Key key = new Key(k);
                float w = unit * weight(k);
                key.rect.set(x + pad, top + r * rowH + pad, x + w - pad, top + (r + 1) * rowH - pad);
                keys.add(key);
                x += w;
            }
        }
    }

    private String shown(String label) {
        if (label.equals(SPACE)) return "yozuv";
        if (label.length() == 1 && shift > 0 && Character.isLetter(label.charAt(0))) return label.toUpperCase();
        return label;
    }

    @Override protected void onDraw(Canvas canvas) {
        boolean d = dark();
        canvas.drawColor(d ? 0xFF101826 : 0xFFE3E8F0);
        for (Key k : keys) {
            boolean isNewLetter = "öğşçÖĞŞÇўқғҳ".indexOf(k.label) >= 0;
            int fill = k == pressed ? (d ? 0xFF3A4A66 : 0xFFB9C6DA)
                : k.special ? (d ? 0xFF22304A : 0xFFC4CEDD) : (d ? 0xFF2B3954 : 0xFFFFFFFF);
            if (k.label.equals(ENTER)) fill = k == pressed ? 0xFF0F6E80 : 0xFF12A0B0;
            if (k.label.equals(SHIFT) && shift > 0) fill = shift == 2 ? 0xFF0D2A6E : 0xFF1A4FB4;
            keyPaint.setColor(fill);
            canvas.drawRoundRect(k.rect, 8 * dp, 8 * dp, keyPaint);
            String text = shown(k.label);
            boolean light = k.label.equals(ENTER) || (k.label.equals(SHIFT) && shift > 0);
            textPaint.setColor(light ? 0xFFFFFFFF : isNewLetter ? (d ? 0xFFF7C55C : 0xFFA36A00) : (d ? 0xFFE8EEF7 : 0xFF10233F));
            textPaint.setTextSize((k.special && !k.label.equals(SPACE) ? 15 : (k.label.equals(SPACE) ? 14 : 22)) * dp);
            textPaint.setFakeBoldText(isNewLetter);
            if (k.label.equals(SPACE)) textPaint.setColor(d ? 0xFF9AA8BD : 0xFF586478);
            float y = k.rect.centerY() - (textPaint.descent() + textPaint.ascent()) / 2;
            canvas.drawText(text, k.rect.centerX(), y, textPaint);
        }
    }

    private Key keyAt(float x, float y) {
        Key best = null; float bestD = Float.MAX_VALUE;
        for (Key k : keys) {
            if (k.rect.contains(x, y)) return k;
            float dx = Math.max(0, Math.max(k.rect.left - x, x - k.rect.right)), dy = Math.max(0, Math.max(k.rect.top - y, y - k.rect.bottom));
            float dist = dx * dx + dy * dy;
            if (dist < bestD) { bestD = dist; best = k; }
        }
        return bestD < 400 * dp ? best : null;
    }

    private final Runnable repeatDel = new Runnable() {
        @Override public void run() {
            if (pressed != null && pressed.label.equals(DEL) && listener != null) { listener.onKey(DEL); repeat.postDelayed(this, 55); }
        }
    };
    private final Runnable longSpace = () -> {
        if (pressed != null && pressed.label.equals(SPACE) && listener != null) { listener.onLongSpace(); pressed = null; invalidate(); }
    };

    @Override public boolean onTouchEvent(MotionEvent e) {
        switch (e.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
                pressed = keyAt(e.getX(), e.getY());
                if (pressed != null) {
                    if (vibrate) performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP);
                    if (pressed.label.equals(DEL)) { listener.onKey(DEL); repeat.postDelayed(repeatDel, 400); }
                    if (pressed.label.equals(SPACE)) repeat.postDelayed(longSpace, 500);
                }
                invalidate();
                return true;
            case MotionEvent.ACTION_MOVE:
                Key k = keyAt(e.getX(), e.getY());
                if (k != pressed && pressed != null && !pressed.label.equals(DEL)) { pressed = k; invalidate(); }
                return true;
            case MotionEvent.ACTION_UP:
                repeat.removeCallbacksAndMessages(null);
                if (pressed != null && !pressed.label.equals(DEL) && listener != null) listener.onKey(shown(pressed.label).equals("yozuv") ? SPACE : shown(pressed.label));
                pressed = null;
                invalidate();
                return true;
            case MotionEvent.ACTION_CANCEL:
                repeat.removeCallbacksAndMessages(null);
                pressed = null;
                invalidate();
                return true;
        }
        return super.onTouchEvent(e);
    }
}
