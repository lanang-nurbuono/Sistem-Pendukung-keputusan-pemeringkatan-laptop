document.querySelectorAll('form[data-confirm]').forEach(f =>
  f.addEventListener('submit', e => { if (!confirm(f.dataset.confirm)) e.preventDefault(); }));
const src = document.getElementById('data-grafik');
if (src && window.Chart) {
  const d = JSON.parse(src.textContent);
  new Chart(document.getElementById('grafik'), {
    type: 'bar',
    data: { labels: d.label, datasets: [{ label: 'Nilai preferensi', data: d.nilai, backgroundColor: '#14274e' }] },
    options: { indexAxis: 'y', maintainAspectRatio: false, scales: { x: { min: 0, max: 1 } } }
  });
}
