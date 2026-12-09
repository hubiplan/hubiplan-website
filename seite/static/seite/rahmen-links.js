// Links aus der Vorschau im Rahmen von HUBIplan (Ralf 09.12.2026): Die Vorschau steht in
// HUBIplan in einem Rahmen. Seiten außerhalb der Webseite (z. B. „Antrag ausfüllen“ im
// Mitgliederbereich) lassen sich aus Sicherheitsgründen nicht einrahmen und zeigten nur
// „Verbindung verweigert“. Solche Links öffnen in der Vorschau deshalb in einem neuen Tab;
// Links innerhalb der Webseite bleiben im Rahmen. Nur in der Vorschau geladen.
(function () {
  'use strict'
  if (window.parent === window) return
  var skript = document.currentScript
  var basis = new URL((skript && skript.getAttribute('data-basis')) || '/', window.location.href)

  function innerhalb(url) {
    if (url.origin !== basis.origin) return false
    return url.pathname.indexOf(basis.pathname) === 0
  }

  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a[href]') : null
    if (!a || a.hasAttribute('target') || a.hasAttribute('download')) return
    var url
    try {
      url = new URL(a.getAttribute('href'), window.location.href)
    } catch (err) {
      return
    }
    if (url.protocol !== 'http:' && url.protocol !== 'https:') return
    if (innerhalb(url)) return
    a.setAttribute('target', '_blank')
    var rel = (a.getAttribute('rel') || '').split(/\s+/)
    if (rel.indexOf('noopener') < 0) rel.push('noopener')
    a.setAttribute('rel', rel.join(' ').trim())
  })
})()
