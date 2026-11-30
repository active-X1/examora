// Two ways to build the app (see mobile/README.md):
//  * bundled (default): the React app is built with VITE_AUTH_MODE=token and packed into the APK (webDir www-app)
//  * remote: set CAP_SERVER_URL and the APK just opens your deployed website (webDir www)
const remote = (process.env.CAP_SERVER_URL || '').replace(/\/+$/, '')
if (remote && !/^https:\/\/[^/]+/.test(remote)) {
  throw new Error('CAP_SERVER_URL must start with https://, e.g. https://examora.vercel.app')
}

const config = {
  appId: 'com.examora.app',
  appName: 'EXAMORA',
  webDir: remote ? 'www' : 'www-app',
  backgroundColor: '#101827',
}
if (remote) config.server = { url: remote, cleartext: false, errorPath: 'offline.html' }

module.exports = config
