package uz.yozuv.keyboard;

import android.content.SharedPreferences;
import android.inputmethodservice.InputMethodService;
import android.text.InputType;
import android.view.KeyEvent;
import android.view.View;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputConnection;
import android.view.inputmethod.InputMethodManager;

/**
 * The yozuv keyboard. When a word is finished (space, punctuation, enter), a word typed in the old
 * Latin spelling is replaced by the new alphabet: shahar -> şahar. A certainly Uzbek word does not wait for
 * the space. Backspace right after brings the typed word back.
 * Nothing leaves the phone.
 */
public class YozuvKeyboard extends InputMethodService implements KeyboardView.Listener {
    private static final String BOUNDARY = " .,!?;:)]}\"»…\n";
    private KeyboardView view;
    private final AutoCorrect auto = new AutoCorrect();
    private boolean correctHere;
    private String lastWord, lastOut, lastBoundary;   // the last correction, for Backspace
    private int lastStart, length;                    // where it began; how long the text was

    private SharedPreferences prefs() { return getSharedPreferences("settings", MODE_PRIVATE); }

    @Override public View onCreateInputView() {
        view = new KeyboardView(this);
        view.setListener(this);
        return view;
    }

    @Override public void onStartInputView(EditorInfo info, boolean restarting) {
        super.onStartInputView(info, restarting);
        int cls = info.inputType & InputType.TYPE_MASK_CLASS, variation = info.inputType & InputType.TYPE_MASK_VARIATION;
        boolean secret = variation == InputType.TYPE_TEXT_VARIATION_PASSWORD || variation == InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD
            || variation == InputType.TYPE_TEXT_VARIATION_WEB_PASSWORD;
        boolean address = variation == InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS || variation == InputType.TYPE_TEXT_VARIATION_URI
            || variation == InputType.TYPE_TEXT_VARIATION_WEB_EMAIL_ADDRESS;
        correctHere = cls == InputType.TYPE_CLASS_TEXT && !secret && !address && prefs().getBoolean("autocorrect", true);
        lastWord = null;
        auto.reset();
        length = 0;
        if (view != null) {
            view.setVibrate(prefs().getBoolean("vibrate", true));
            if (cls == InputType.TYPE_CLASS_NUMBER || cls == InputType.TYPE_CLASS_PHONE) { if (!isSymbols()) view.toggleSymbols(); }
            updateShift();
        }
    }

    private boolean symbols;
    private boolean isSymbols() { return symbols; }

    private void updateShift() {
        InputConnection ic = getCurrentInputConnection();
        if (view == null || ic == null || view.shift() == 2) return;
        EditorInfo ei = getCurrentInputEditorInfo();
        int caps = ei != null && ei.inputType != 0 ? ic.getCursorCapsMode(ei.inputType) : 0;
        view.setShift(caps != 0 ? 1 : 0);
    }

    @Override public void onKey(String key) {
        InputConnection ic = getCurrentInputConnection();
        if (ic == null) return;
        switch (key) {
            case KeyboardView.SHIFT:
                view.setShift(view.shift() == 0 ? 1 : view.shift() == 1 ? 2 : 0);
                return;
            case KeyboardView.MODE: case KeyboardView.ABC:
                symbols = !symbols; view.toggleSymbols(); return;
            case KeyboardView.LANG_CYR: case KeyboardView.LANG_LAT:
                view.toggleScript(); symbols = false; return;
            case KeyboardView.DEL:
                if (lastWord != null && takeBack(ic)) return;
                lastWord = null;
                CharSequence sel = ic.getSelectedText(0);
                if (sel != null && sel.length() > 0) ic.commitText("", 1);
                else sendDownUpKeyEvents(KeyEvent.KEYCODE_DEL);
                // the key event may not have reached the field yet, so count it ourselves
                length = Math.max(0, sel != null && sel.length() > 0 ? before(ic).length() : length - 1);
                auto.erasedTo(length);
                updateShift();
                return;
            case KeyboardView.ENTER: {
                EditorInfo ei = getCurrentInputEditorInfo();
                int action = ei == null ? EditorInfo.IME_ACTION_NONE : ei.imeOptions & EditorInfo.IME_MASK_ACTION;
                boolean multiLine = ei != null && (ei.inputType & InputType.TYPE_TEXT_FLAG_MULTI_LINE) != 0;
                boolean noEnter = ei != null && (ei.imeOptions & EditorInfo.IME_FLAG_NO_ENTER_ACTION) != 0;
                if (!multiLine && !noEnter && action != EditorInfo.IME_ACTION_NONE && action != EditorInfo.IME_ACTION_UNSPECIFIED) {
                    finishWord(ic, "");
                    ic.performEditorAction(action);
                } else finishWord(ic, "\n");
                updateShift();
                return;
            }
            default:
                if (key.length() == 1 && BOUNDARY.indexOf(key.charAt(0)) >= 0) { finishWord(ic, key); updateShift(); return; }
                startOver(ic);
                // "shahar." then "uz", or "shahar" then "@": an address, so the typed form returns
                if (lastWord != null && (lastBoundary.equals(".") ? Character.isLetterOrDigit(key.charAt(0))
                        : lastBoundary.isEmpty() && "@_/\\".contains(key))) takeBack(ic);
                ic.commitText(key, 1);
                lastWord = null;
                length = before(ic).length();
                if (correctHere && AutoCorrect.isSure(AutoCorrect.lastWord(before(ic)))) finishWord(ic, "");
                if (view.shift() == 1) updateShift();
        }
    }

    private CharSequence before(InputConnection ic) {
        CharSequence text = ic.getTextBeforeCursor(4000, 0);
        return text == null ? "" : text;
    }

    /** The app emptied the field (a message was sent): a new text. */
    private void startOver(InputConnection ic) {
        if (length > 0 && before(ic).length() == 0) { auto.reset(); length = 0; }
    }

    /** Correct the word before the cursor (if it is in the old spelling), then type the boundary. */
    private void finishWord(InputConnection ic, String boundary) {
        startOver(ic);
        CharSequence typed = before(ic);
        String word = AutoCorrect.lastWord(typed);
        // the space after a word corrected without waiting: Backspace still brings it back
        if (lastWord != null && lastBoundary.isEmpty() && word.equals(lastOut) && !boundary.isEmpty()) lastBoundary = boundary;
        else lastWord = null;
        if (correctHere) {
            String out = word.isEmpty() ? null : auto.correction(word, typed.subSequence(0, typed.length() - word.length()));
            if (out != null) {
                ic.beginBatchEdit();
                ic.deleteSurroundingText(word.length(), 0);
                ic.commitText(out + boundary, 1);
                ic.endBatchEdit();
                lastWord = word; lastOut = out; lastBoundary = boundary;
                lastStart = typed.length() - word.length();
                auto.corrected(lastStart, word, out);
                length = lastStart + out.length() + boundary.length();
                return;
            }
        }
        if (!boundary.isEmpty()) ic.commitText(boundary, 1);
        length = before(ic).length();
    }

    /** Backspace right after a correction: the typed word comes back and stays there. */
    private boolean takeBack(InputConnection ic) {
        String expected = lastOut + lastBoundary;
        CharSequence before = ic.getTextBeforeCursor(expected.length(), 0);
        if (before == null || !before.toString().equals(expected)) { lastWord = null; return false; }
        ic.beginBatchEdit();
        ic.deleteSurroundingText(expected.length(), 0);
        ic.commitText(lastWord + lastBoundary, 1);
        ic.endBatchEdit();
        auto.takenBack(lastStart, lastWord);
        length = lastStart + lastWord.length() + lastBoundary.length();
        lastWord = null;
        return true;
    }

    @Override public void onLongSpace() {
        InputMethodManager imm = (InputMethodManager) getSystemService(INPUT_METHOD_SERVICE);
        if (imm != null) imm.showInputMethodPicker();
    }
}
