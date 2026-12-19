package uz.yozuv.keyboard;

import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.res.Configuration;
import android.net.Uri;
import android.os.Bundle;
import android.provider.Settings;
import android.text.InputType;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.inputmethod.InputMethodInfo;
import android.view.inputmethod.InputMethodManager;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

/** Setup: turn the keyboard on, choose it, try it, settings. */
public class MainActivity extends Activity {
    private TextView step1State;
    private float dp;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        dp = getResources().getDisplayMetrics().density;
        boolean dark = (getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
        int ink = dark ? 0xFFE8EEF7 : 0xFF10233F, muted = dark ? 0xFF9AA8BD : 0xFF586478;
        SharedPreferences prefs = getSharedPreferences("settings", MODE_PRIVATE);

        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        int pad = (int) (22 * dp);
        col.setPadding(pad, pad, pad, pad);

        ImageView logo = new ImageView(this);
        logo.setImageResource(R.mipmap.ic_launcher);
        col.addView(logo, new LinearLayout.LayoutParams((int) (64 * dp), (int) (64 * dp)));
        col.addView(text(getString(R.string.title), 26, ink, true));
        col.addView(text(getString(R.string.intro), 16, muted, false));

        col.addView(text(getString(R.string.step1), 18, ink, true));
        step1State = text("", 15, 0xFF12A0B0, true);
        col.addView(step1State);
        col.addView(button(getString(R.string.step1_btn), () -> startActivity(new Intent(Settings.ACTION_INPUT_METHOD_SETTINGS))));

        col.addView(text(getString(R.string.step2), 18, ink, true));
        col.addView(button(getString(R.string.step2_btn), () -> {
            InputMethodManager imm = (InputMethodManager) getSystemService(INPUT_METHOD_SERVICE);
            if (imm != null) imm.showInputMethodPicker();
        }));

        col.addView(text(getString(R.string.step3), 18, ink, true));
        EditText field = new EditText(this);
        field.setHint(R.string.try_hint);
        field.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_MULTI_LINE);
        field.setMinLines(3);
        field.setGravity(Gravity.TOP);
        col.addView(field);

        CheckBox auto = new CheckBox(this);
        auto.setText(R.string.autocorrect);
        auto.setTextSize(16);
        auto.setChecked(prefs.getBoolean("autocorrect", true));
        auto.setOnCheckedChangeListener((v, on) -> prefs.edit().putBoolean("autocorrect", on).apply());
        col.addView(auto);
        CheckBox vib = new CheckBox(this);
        vib.setText(R.string.vibrate);
        vib.setTextSize(16);
        vib.setChecked(prefs.getBoolean("vibrate", true));
        vib.setOnCheckedChangeListener((v, on) -> prefs.edit().putBoolean("vibrate", on).apply());
        col.addView(vib);

        col.addView(text(getString(R.string.privacy), 14, muted, false));
        TextView site = text(getString(R.string.site), 15, 0xFF1A4FB4, false);
        site.setOnClickListener(v -> startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse("https://yozuv-bot.vercel.app"))));
        col.addView(site);

        ScrollView scroll = new ScrollView(this);
        scroll.addView(col);
        setContentView(scroll);
    }

    @Override protected void onResume() {
        super.onResume();
        step1State.setText(enabled() ? getString(R.string.enabled_ok) : "");
    }

    private boolean enabled() {
        InputMethodManager imm = (InputMethodManager) getSystemService(INPUT_METHOD_SERVICE);
        if (imm == null) return false;
        for (InputMethodInfo i : imm.getEnabledInputMethodList()) if (i.getPackageName().equals(getPackageName())) return true;
        return false;
    }

    private TextView text(String s, int sp, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
        t.setTextColor(color);
        if (bold) t.setTypeface(t.getTypeface(), android.graphics.Typeface.BOLD);
        t.setPadding(0, (int) (14 * dp), 0, (int) (4 * dp));
        return t;
    }

    private Button button(String label, Runnable r) {
        Button btn = new Button(this);
        btn.setText(label);
        btn.setAllCaps(false);
        btn.setOnClickListener(v -> r.run());
        return btn;
    }
}
