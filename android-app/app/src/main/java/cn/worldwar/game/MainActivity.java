package cn.worldwar.game;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.pm.PackageInfo;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.JsResult;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.PrintWriter;
import java.io.StringWriter;
import java.nio.charset.StandardCharsets;
import java.util.Collections;

public final class MainActivity extends Activity {
    // Keep this origin and path stable across app updates: Web Storage is origin-scoped.
    private static final String GAME_URL = "https://appassets.androidplatform.net/assets/index.html";
    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private WebView webView;
    private AlertDialog javascriptDialog;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        try {
            Window window = getWindow();
            window.setBackgroundDrawableResource(android.R.color.black);
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                WindowManager.LayoutParams params = window.getAttributes();
                params.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
                window.setAttributes(params);
            }
            startGame();
        } catch (Exception | LinkageError error) {
            showFailure("游戏启动失败", "初始化过程中发生异常。", error, webView);
        }
    }

    // Called on the UI thread, including when the player retries after a failure.
    private void startGame() {
        try {
            WebView view = new WebView(this);
            webView = view;
            view.setBackgroundColor(Color.BLACK);
            WebSettings settings = view.getSettings();
            settings.setJavaScriptEnabled(true);
            settings.setDomStorageEnabled(true);
            settings.setAllowFileAccess(false);
            settings.setAllowContentAccess(false);
            settings.setAllowFileAccessFromFileURLs(false);
            settings.setAllowUniversalAccessFromFileURLs(false);
            settings.setJavaScriptCanOpenWindowsAutomatically(false);
            settings.setSupportMultipleWindows(false);
            settings.setGeolocationEnabled(false);
            settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
            view.setWebViewClient(new GameClient());
            view.setWebChromeClient(new GameChromeClient());
            setContentView(view);
            hideSystemBars();
            view.loadUrl(GAME_URL);
        } catch (Exception | LinkageError error) {
            showFailure("游戏启动失败", "WebView 初始化或加载过程中发生异常。", error, webView);
        }
    }

    private final class GameClient extends WebViewClient {
        // shouldInterceptRequest runs off the UI thread. Keep the actual exception for diagnostics.
        private volatile Throwable assetFailure;

        @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            return !isGameUrl(request.getUrl());
        }

        @SuppressWarnings("deprecation")
        @Override public boolean shouldOverrideUrlLoading(WebView view, String url) {
            return !GAME_URL.equals(url);
        }

        @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
            if ("GET".equals(request.getMethod()) && isGameUrl(request.getUrl())) {
                try {
                    return new WebResourceResponse("text/html", "UTF-8", 200, "OK",
                            Collections.singletonMap("Cache-Control", "no-store"),
                            getAssets().open("index.html"));
                } catch (IOException | RuntimeException error) {
                    if (request.isForMainFrame()) {
                        assetFailure = error;
                        mainHandler.post(() -> {
                            if (view == webView && !isFinishing() && !isDestroyed()) {
                                showFailure("游戏资源加载失败", "无法读取本地游戏资源。", error, view);
                            }
                        });
                    }
                    return response(500, "Internal Server Error");
                }
            }
            return response(403, "Forbidden");
        }

        @Override public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
            if (request.isForMainFrame() && view == webView) {
                showFailure("游戏页面加载失败", "错误码：" + error.getErrorCode()
                        + "\n说明：" + error.getDescription() + "\n地址：" + request.getUrl(), null, view);
            }
        }

        @Override public void onReceivedHttpError(WebView view, WebResourceRequest request,
                                                   WebResourceResponse errorResponse) {
            if (request.isForMainFrame() && view == webView) {
                showFailure("游戏资源加载失败", "资源状态：" + errorResponse.getStatusCode()
                        + " " + errorResponse.getReasonPhrase() + "\n地址：" + request.getUrl(),
                        assetFailure, view);
            }
        }

        @Override public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
            String explanation = "WebView 渲染进程已退出；这不一定表示游戏数据丢失。"
                    + "\n系统报告发生崩溃：" + (detail.didCrash() ? "是" : "否")
                    + "\n退出时渲染进程优先级：" + detail.rendererPriorityAtExit()
                    + "\n此回调不提供异常堆栈。";
            if (view == webView && !isFinishing() && !isDestroyed()) {
                showFailure("游戏渲染进程退出", explanation, null, view);
            } else {
                disposeWebView(view);
            }
            return true;
        }
    }

    private final class GameChromeClient extends WebChromeClient {
        @Override public boolean onJsAlert(WebView view, String url, String message, JsResult result) {
            return showJavascriptDialog(view, url, message, result, false);
        }

        @Override public boolean onJsConfirm(WebView view, String url, String message, JsResult result) {
            return showJavascriptDialog(view, url, message, result, true);
        }
    }

    private boolean showJavascriptDialog(WebView view, String url, String message,
                                         JsResult result, boolean confirm) {
        if (view != webView || !GAME_URL.equals(url) || isFinishing() || isDestroyed()) {
            result.cancel();
            return true;
        }
        AlertDialog.Builder builder = new AlertDialog.Builder(this).setTitle("全球战线")
                .setMessage(message)
                .setPositiveButton("确定", (dialog, which) -> result.confirm())
                .setOnCancelListener(dialog -> result.cancel());
        if (confirm) builder.setNegativeButton("取消", (dialog, which) -> result.cancel());
        javascriptDialog = builder.create();
        javascriptDialog.setOnDismissListener(dialog -> {
            if (javascriptDialog == dialog) javascriptDialog = null;
        });
        javascriptDialog.show();
        return true;
    }

    private static boolean isGameUrl(Uri uri) {
        return uri != null && GAME_URL.equals(uri.toString());
    }

    private static WebResourceResponse response(int status, String reason) {
        return new WebResourceResponse("text/plain", "UTF-8", status, reason,
                Collections.singletonMap("Cache-Control", "no-store"),
                new ByteArrayInputStream(reason.getBytes(StandardCharsets.UTF_8)));
    }

    // WebViewClient callbacks that touch views run on the UI thread; interception posts here.
    private void showFailure(String title, String detail, Throwable error, WebView failedView) {
        if (isFinishing() || isDestroyed()) return;
        Throwable cleanupError = disposeWebView(failedView);
        StringBuilder report = new StringBuilder(detail).append("\n\n");
        if (error != null) report.append("异常堆栈：\n").append(stackTrace(error)).append("\n");
        if (cleanupError != null) report.append("清理 WebView 时的异常：\n")
                .append(stackTrace(cleanupError)).append("\n");
        report.append("设备：").append(Build.MANUFACTURER).append(" ").append(Build.MODEL)
                .append("\nAndroid：").append(Build.VERSION.RELEASE)
                .append("（API ").append(Build.VERSION.SDK_INT).append("）")
                .append("\n应用版本：1.10（versionCode 11）")
                .append("\nWebView 提供程序：").append(webViewProvider());

        int padding = (int) (16 * getResources().getDisplayMetrics().density + 0.5f);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(padding, padding, padding, padding);
        root.setBackgroundColor(Color.WHITE);
        root.setOnApplyWindowInsetsListener((v, insets) -> {
            int left = insets.getSystemWindowInsetLeft();
            int top = insets.getSystemWindowInsetTop();
            int right = insets.getSystemWindowInsetRight();
            int bottom = insets.getSystemWindowInsetBottom();
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P && insets.getDisplayCutout() != null) {
                left = Math.max(left, insets.getDisplayCutout().getSafeInsetLeft());
                top = Math.max(top, insets.getDisplayCutout().getSafeInsetTop());
                right = Math.max(right, insets.getDisplayCutout().getSafeInsetRight());
                bottom = Math.max(bottom, insets.getDisplayCutout().getSafeInsetBottom());
            }
            v.setPadding(padding + left, padding + top, padding + right, padding + bottom);
            return insets;
        });
        ScrollView scroll = new ScrollView(this);
        LinearLayout content = new LinearLayout(this);
        content.setOrientation(LinearLayout.VERTICAL);
        TextView heading = new TextView(this);
        heading.setText(title);
        heading.setTextColor(Color.BLACK);
        heading.setTextSize(20);
        heading.setTypeface(null, android.graphics.Typeface.BOLD);
        content.addView(heading);
        TextView guidance = new TextView(this);
        guidance.setText("请截图并向开发者反馈（可滚动查看详情）。可尝试更新系统 WebView 或 Chrome 后重试。为保留存档，请勿卸载应用或清除应用数据。");
        guidance.setTextColor(Color.BLACK);
        guidance.setTextSize(16);
        content.addView(guidance);
        TextView diagnostics = new TextView(this);
        diagnostics.setText(report.toString());
        diagnostics.setTextColor(Color.DKGRAY);
        diagnostics.setTextSize(14);
        diagnostics.setTextIsSelectable(true);
        content.addView(diagnostics);
        scroll.addView(content);
        root.addView(scroll, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1));
        Button retry = new Button(this);
        retry.setText("重试");
        retry.setOnClickListener(v -> startGame());
        root.addView(retry, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        setContentView(root);
        root.requestApplyInsets();
        heading.sendAccessibilityEvent(android.view.accessibility.AccessibilityEvent.TYPE_VIEW_FOCUSED);
    }

    private static String stackTrace(Throwable error) {
        StringWriter text = new StringWriter();
        error.printStackTrace(new PrintWriter(text));
        return text.toString();
    }

    private static String webViewProvider() {
        try {
            PackageInfo provider = WebView.getCurrentWebViewPackage();
            return provider == null ? "不可用或尚未加载" : provider.packageName + " " + provider.versionName;
        } catch (Exception | LinkageError error) {
            return "获取失败：" + error;
        }
    }

    // Remove a dead WebView from its parent before destroying it; never reuse it on retry.
    private Throwable disposeWebView(WebView view) {
        if (view == null) return null;
        Throwable failure = null;
        if (view == webView) {
            webView = null;
            if (javascriptDialog != null) {
                try {
                    javascriptDialog.dismiss();
                } catch (Exception | LinkageError error) {
                    failure = error;
                }
                javascriptDialog = null;
            }
        }
        try {
            if (view.getParent() instanceof ViewGroup) ((ViewGroup) view.getParent()).removeView(view);
        } catch (Exception | LinkageError error) {
            if (failure == null) failure = error;
            else failure.addSuppressed(error);
        }
        try {
            view.destroy();
        } catch (Exception | LinkageError error) {
            if (failure == null) failure = error;
            else failure.addSuppressed(error);
        }
        return failure;
    }

    @SuppressWarnings("deprecation")
    private void hideSystemBars() {
        // A window can exist before its DecorView. Do not query the insets controller
        // until a view has been installed; focus changes will retry after attachment.
        Window window = getWindow();
        View decor = window.peekDecorView();
        if (decor == null) return;
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                window.setDecorFitsSystemWindows(false);
                WindowInsetsController controller = decor.getWindowInsetsController();
                if (controller != null) {
                    controller.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
                    controller.hide(WindowInsets.Type.systemBars());
                }
            } else {
                decor.setSystemUiVisibility(
                        View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_FULLSCREEN
                        | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                        | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
            }
        } catch (RuntimeException | LinkageError error) {
            // Immersive mode is optional: don't crash the game if the platform rejects it.
            Log.w("WorldFront", "Unable to hide system bars", error);
        }
    }

    @Override public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) hideSystemBars();
    }

    // A WebView may remain alive while its Activity is backgrounded. Notify the
    // game explicitly so active-play time and held-touch deployment stop.
    @Override protected void onPause() {
        if (webView != null) {
            try {
                webView.evaluateJavascript("if(window.setAppForeground)window.setAppForeground(false)", null);
                webView.onPause();
            } catch (RuntimeException error) {
                Log.w("WorldFront", "Unable to suspend game WebView", error);
            }
        }
        super.onPause();
    }

    @Override protected void onResume() {
        super.onResume();
        if (webView != null) {
            try {
                webView.onResume();
                webView.evaluateJavascript("if(window.setAppForeground)window.setAppForeground(true)", null);
            } catch (RuntimeException error) {
                Log.w("WorldFront", "Unable to resume game WebView", error);
            }
        }
    }

    @SuppressWarnings("deprecation")
    @Override public void onBackPressed() {
        if (webView == null) {
            finish();
            return;
        }
        new AlertDialog.Builder(this).setTitle("退出游戏？")
                .setMessage("游戏会自动保存当前战局。")
                .setNegativeButton("继续游戏", (dialog, which) -> dialog.dismiss())
                .setPositiveButton("退出", (dialog, which) -> finish())
                .show();
    }

    @Override protected void onDestroy() {
        disposeWebView(webView);
        super.onDestroy();
    }
}
