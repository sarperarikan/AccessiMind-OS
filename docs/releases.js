// The static links remain usable offline or when GitHub rate limits the feed.
(async () => {
  const project = 'sarperarikan/AccessiMind-OS';
  const link = document.getElementById('recent');
  try {
    const response = await fetch('https://api.github.com/repos/' + project + '/releases?per_page=10', {credentials:'omit'});
    if (!response.ok) return;
    const releases = await response.json();
    const latest = releases.find(r => !r.draft && /^v[0-9]+(\.[0-9]+){1,3}$/.test(r.tag_name) &&
      ['Panel-Installed.exe', 'Panel-Portable.exe'].every(name => r.assets?.some(asset => asset.name === name)));
    if (!latest) return;
    const tr = document.documentElement.lang === 'tr';
    const a = document.createElement('a');
    a.href = 'https://github.com/' + project + '/releases/tag/' + latest.tag_name;
    a.textContent = (tr ? 'Son Windows paneli sürümü ' : 'Latest Windows panel release ') + latest.tag_name +
      (latest.prerelease ? (tr ? ' (ön sürüm)' : ' (preview)') : '');
    link.before(a, ' · ');
  } catch { /* Static links remain available. */ }
})();
