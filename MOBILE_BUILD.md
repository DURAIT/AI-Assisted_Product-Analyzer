# ReviewLens mobile builds

ReviewLens ships as the existing web app plus:

- An installable Android / iOS PWA
- Native Android and iOS wrappers generated with Ionic Capacitor (`frontend/android`, `frontend/ios`)

The production API used by native builds is `https://reviewlens.srv2067534.hstgr.cloud`.

## Install the Android APK

1. Open the latest **Mobile builds** GitHub Actions run for this repository.
2. Download the `ReviewLens-android.apk` artifact and unzip it if GitHub wraps the file.
3. Copy `ReviewLens-android.apk` (or `app-debug.apk`) to the phone.
4. On the phone, open the file and allow installs from that source if Android asks.
5. Launch **ReviewLens**, sign in, and analyze products as on the website.

Debug APKs are for sideloading and testing. Play Store distribution needs a signed release build from Android Studio or CI secrets.

Local debug build:

```bash
cd frontend
npm install
npm run build:mobile
cd android
./gradlew assembleDebug
```

The APK is written to `frontend/android/app/build/outputs/apk/debug/app-debug.apk`.

## Install on iPhone today (no Mac required)

1. Open [https://reviewlens.srv2067534.hstgr.cloud](https://reviewlens.srv2067534.hstgr.cloud) in **Safari**.
2. Tap the **Share** button.
3. Tap **Add to Home Screen**.
4. Confirm the name **ReviewLens** and tap **Add**.

The home-screen app runs standalone, uses the same account as the website, and respects the iPhone safe areas.

## Native iOS app, TestFlight, and the App Store

A signed iOS build needs a Mac with Xcode:

```bash
cd frontend
npm install
npm run build:mobile
npx cap open ios
```

Then in Xcode:

1. Select the **App** target and set your Team, bundle id `app.reviewlens.mobile`, and signing certificate.
2. Run on a simulator or device to verify login, analyze, share, and buy links.
3. Archive with **Product → Archive**, then distribute to TestFlight or the App Store.

GitHub Actions can also verify an **unsigned** iOS compile. Trigger **Mobile builds** with **Run workflow**, or push a git tag. The iOS job stays manual so macOS minutes are not spent on every commit. Capacitor 8 uses Swift Package Manager for this project; the workflow installs CocoaPods only if a `Podfile` is present.

## Useful npm scripts

| Script | What it does |
| --- | --- |
| `npm run build` | Production web build into `frontend/dist` (Nginx `/api` proxy, empty API base) |
| `npm run build:mobile` | Builds with `VITE_API_BASE_URL=https://reviewlens.srv2067534.hstgr.cloud` and runs `npx cap sync` |
| `npm run cap:sync` | Copies the latest `dist` into the native projects |
| `npm run cap:android` | Syncs and opens Android Studio |
| `npm run cap:ios` | Syncs and opens Xcode |

Native apps call the hosted API directly. The backend allows Capacitor origins `capacitor://localhost`, `https://localhost`, and `http://localhost` in addition to `CORS_ORIGINS`.
