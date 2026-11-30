// The APK loads the deployed EXAMORA website (same origin as the API proxy), so the
// session + CSRF cookie design from ADR 0002 works unchanged. Set CAP_SERVER_URL to that address.
const url = (process.env.CAP_SERVER_URL || '').replace(/\/+$/, '')
if (!/^https:\/\/[^/]+/.test(url)) {
  throw new Error('Set CAP_SERVER_URL to your deployed EXAMORA address, e.g. https://examora.vercel.app')
}

module.exports = {
  appId: 'com.examora.app',
  appName: 'EXAMORA',
  webDir: 'www',
  backgroundColor: '#101827',
  server: { url, cleartext: false, errorPath: 'offline.html' },
}
