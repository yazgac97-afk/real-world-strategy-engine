package com.eray.rwse;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;

import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Locale;

/**
 * window.RWSEAndroid — native voice for the WebView page.
 * TTS: android.speech.tts.TextToSpeech (the phone's installed engine, e.g. Google TTS with Turkish voices).
 * STT: android.speech.SpeechRecognizer (one utterance per listen(); the page restarts it in hands-free mode).
 * Results go back to the page through window.__rwseNative.{onSpeak,onStt,onSttEnd}.
 */
public class SpeechBridge implements TextToSpeech.OnInitListener {
    private final Activity act;
    private final WebView web;
    private final Handler main = new Handler(Looper.getMainLooper());
    private TextToSpeech tts;
    private volatile boolean ttsOk = false;
    private SpeechRecognizer sr;

    SpeechBridge(Activity act, WebView web) {
        this.act = act;
        this.web = web;
        this.tts = new TextToSpeech(act, this);
    }

    @Override
    public void onInit(int status) {
        ttsOk = status == TextToSpeech.SUCCESS;
        if (!ttsOk) return;
        tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
            @Override public void onStart(String id) { js("onSpeak", q(id) + ",'start'"); }
            @Override public void onDone(String id) { js("onSpeak", q(id) + ",'done'"); }
            @Override @SuppressWarnings("deprecation") public void onError(String id) { js("onSpeak", q(id) + ",'error'"); }
            @Override public void onError(String id, int code) { js("onSpeak", q(id) + ",'error'"); }
            @Override public void onStop(String id, boolean interrupted) { js("onSpeak", q(id) + ",'done'"); }
        });
    }

    // ------------------------------------------------------------------ text to speech
    @JavascriptInterface
    public boolean ttsReady() {
        return ttsOk;
    }

    @JavascriptInterface
    public void speak(String id, String text, String lang, float rate, float pitch) {
        if (!ttsOk || text == null) {
            js("onSpeak", q(id) + ",'error'");
            return;
        }
        tts.setLanguage(Locale.forLanguageTag(lang == null ? "tr-TR" : lang));
        tts.setSpeechRate(Math.max(0.5f, Math.min(2f, rate)));
        tts.setPitch(Math.max(0.5f, Math.min(2f, pitch)));
        int max = TextToSpeech.getMaxSpeechInputLength();
        String t = text.length() > max ? text.substring(0, max) : text;
        if (tts.speak(t, TextToSpeech.QUEUE_FLUSH, null, id) != TextToSpeech.SUCCESS) {
            js("onSpeak", q(id) + ",'error'");
        }
    }

    @JavascriptInterface
    public void stop() {
        if (tts != null) tts.stop();
    }

    // ------------------------------------------------------------------ speech recognition
    @JavascriptInterface
    public boolean sttAvailable() {
        return SpeechRecognizer.isRecognitionAvailable(act);
    }

    @JavascriptInterface
    public void listen(final String lang) {
        main.post(() -> {
            if (act.checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
                act.requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, 1);
                js("onSttEnd", "-1");
                return;
            }
            if (sr == null) {
                sr = SpeechRecognizer.createSpeechRecognizer(act);
                sr.setRecognitionListener(listener);
            }
            Intent i = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
            i.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
            i.putExtra(RecognizerIntent.EXTRA_LANGUAGE, lang == null ? "tr-TR" : lang);
            i.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);
            i.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);
            sr.startListening(i);
        });
    }

    @JavascriptInterface
    public void stopListening() {
        main.post(() -> {
            if (sr != null) sr.stopListening();
        });
    }

    private final RecognitionListener listener = new RecognitionListener() {
        @Override public void onReadyForSpeech(Bundle params) { }
        @Override public void onBeginningOfSpeech() { }
        @Override public void onRmsChanged(float rmsdB) { }
        @Override public void onBufferReceived(byte[] buffer) { }
        @Override public void onEndOfSpeech() { }
        @Override public void onEvent(int eventType, Bundle params) { }

        @Override public void onPartialResults(Bundle b) {
            String t = first(b);
            if (t != null && !t.isEmpty()) js("onStt", q(t) + ",false");
        }

        @Override public void onResults(Bundle b) {
            String t = first(b);
            if (t != null && !t.isEmpty()) js("onStt", q(t) + ",true");
            js("onSttEnd", "0");
        }

        @Override public void onError(int error) {
            js("onSttEnd", String.valueOf(error));
        }
    };

    private static String first(Bundle b) {
        if (b == null) return null;
        ArrayList<String> r = b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
        return (r == null || r.isEmpty()) ? null : r.get(0);
    }

    // ------------------------------------------------------------------ plumbing
    private static String q(String s) {
        return JSONObject.quote(s == null ? "" : s);
    }

    private void js(String fn, String args) {
        final String script = "window.__rwseNative&&window.__rwseNative." + fn + "(" + args + ")";
        main.post(() -> web.evaluateJavascript(script, null));
    }

    void destroy() {
        if (tts != null) {
            tts.stop();
            tts.shutdown();
            tts = null;
        }
        if (sr != null) {
            sr.destroy();
            sr = null;
        }
    }
}
