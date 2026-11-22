package com.eray.rwse;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.view.WindowManager;
import android.webkit.CookieManager;
import android.webkit.WebBackForwardList;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

/**
 * Thin Android client for Real World Strategy Engine.
 *
 * The engine (scenarios, AI calls, figures, analysis) runs on the user's Windows PC (Baslat_Telefon.bat).
 * This app shows the same interface full-screen and adds what a WebView lacks: native text-to-speech and
 * speech recognition (see SpeechBridge). API keys never reach the phone.
 */
public class MainActivity extends Activity {
    static final String START = "file:///android_asset/start.html";

    private WebView web;
    private SpeechBridge speech;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        getWindow().setStatusBarColor(Color.rgb(11, 11, 12));
        getWindow().setNavigationBarColor(Color.rgb(11, 11, 12));

        web = new WebView(this);
        web.setBackgroundColor(Color.rgb(11, 11, 12));
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);   // NPC video clips and voice start without an extra tap
        s.setUserAgentString(s.getUserAgentString() + " RWSEAndroid/6.0");
        CookieManager.getInstance().setAcceptCookie(true);

        web.setWebChromeClient(new WebChromeClient());
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri u = request.getUrl();
                String scheme = u.getScheme() == null ? "" : u.getScheme();
                if (scheme.equals("file")) return false;
                Uri cur = view.getUrl() == null ? null : Uri.parse(view.getUrl());
                boolean sameHost = cur != null && u.getHost() != null && u.getHost().equals(cur.getHost());
                boolean fromStart = cur != null && "file".equals(cur.getScheme()) && scheme.equals("http");
                if (sameHost || fromStart) return false;             // stay inside the app
                try {                                                // anything else (e.g. a source link) → browser
                    startActivity(new Intent(Intent.ACTION_VIEW, u));
                } catch (Exception ignored) {
                }
                return true;
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame() && !"file".equals(request.getUrl().getScheme())) {
                    view.loadUrl(START + "#unreachable");
                }
            }
        });

        speech = new SpeechBridge(this, web);
        web.addJavascriptInterface(speech, "RWSEAndroid");
        setContentView(web);

        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, 1);
        }
        if (savedInstanceState != null) web.restoreState(savedInstanceState);
        else web.loadUrl(START);
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        web.saveState(outState);
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        String url = web.getUrl() == null ? "" : web.getUrl();
        if (url.startsWith("file:")) {
            super.onBackPressed();
            return;
        }
        // Let the page close an overlay or go to its start screen first; otherwise show the connection screen.
        web.evaluateJavascript("(function(){try{return window.rwseBack?!!window.rwseBack():false}catch(e){return false}})()", value -> {
            if ("true".equals(value)) return;
            WebBackForwardList list = web.copyBackForwardList();
            int i = list.getCurrentIndex();
            if (i > 0 && list.getItemAtIndex(i - 1).getUrl().startsWith("http")) web.goBack();
            else web.loadUrl(START + "#manual");
        });
    }

    @Override
    protected void onPause() {
        super.onPause();
        CookieManager.getInstance().flush();               // keep the pairing cookie across restarts
        speech.stop();
    }

    @Override
    protected void onDestroy() {
        speech.destroy();
        web.destroy();
        super.onDestroy();
    }
}
