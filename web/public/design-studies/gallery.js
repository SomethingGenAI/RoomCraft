const families = {'agent-a':'Series A / 001–050','agent-b':'Series B / 051–100','agent-c':'Series C / 101–150','agent-d':'Series D / 151–200'};
const query = new URLSearchParams(location.search);
const requested = query.has('id') ? query.get('id').padStart(3, '0') : null;
const mode = query.get('view') === 'furniture' ? 'furniture' : 'room';
if (query.get('capture') === '1') document.body.classList.add('capture');
function studyUrl(id, view = mode) { return `?id=${encodeURIComponent(id)}&view=${view}${query.get('filter') === 'favorites' ? '&filter=favorites' : ''}`; }
function showCards(studies, family, search = '') {
  const cards = document.querySelector('#cards');
  cards.replaceChildren();
  const matching = studies.filter(s => (family === 'all' || (family === 'favorites' ? s.favorite : s.family === family)) && (!search || `${s.id} ${s.name} ${s.description}`.toLowerCase().includes(search.toLowerCase())));
  document.querySelector('#result-count').textContent = `${matching.length} designs`;
  for (const study of matching) {
    const link = document.createElement('a'); link.className = 'card'; link.href = `?id=${encodeURIComponent(study.id)}&view=room${family === 'favorites' ? '&filter=favorites' : ''}`;
    const image = document.createElement('img'); image.src = study.room; image.alt = `${study.name}: complete room`; image.loading = 'lazy';
    const heading = document.createElement('h2'); const number = document.createElement('span'); number.textContent = study.id;
    heading.append(number, document.createTextNode(' '+study.name));
    const description = document.createElement('p'); description.textContent = study.description;
    link.append(image, heading, description); cards.append(link);
  }
}
async function load() {
  const response = await fetch('manifest.json');
  if (!response.ok) throw new Error('The design studies could not be loaded.');
  const studies = await response.json();
  if (studies.length !== 200) {
    document.querySelector('#overview').hidden = true;
    throw new Error('The new collection of 200 designs is being prepared. Please refresh shortly.');
  }
  const selected = studies.find(s => s.id === requested);
  if (requested && !selected) throw new Error('This design does not exist. Return to the gallery to choose a direction.');
  if (selected) {
    document.querySelector('#overview').hidden = true;
    document.querySelector('#detail').hidden = false;
    document.querySelector('#family').textContent = families[selected.family];
    document.querySelector('#name').textContent = `${selected.id} / ${selected.name}`;
    document.querySelector('#description').textContent = selected.description;
    document.title = `RoomCraft — ${selected.name}`;
    const image = document.querySelector('#art'); image.src = selected[mode]; image.alt = `${selected.name}: ${mode === 'room' ? 'complete furnished room' : 'all furniture individually visible'}`;
    document.querySelector('#svg-link').href = selected[mode];
    for (const view of ['room', 'furniture']) {
      const tab = document.querySelector(`#${view}-tab`); tab.href = studyUrl(selected.id, view);
      if (mode === view) tab.setAttribute('aria-current', 'page');
    }
    const navigation = query.get('filter') === 'favorites' && selected.favorite ? studies.filter(s => s.favorite) : studies;
    if (query.get('filter') === 'favorites') {
      document.querySelector('.all-link').href = 'index.html?filter=favorites';
      document.querySelector('.all-link').textContent = 'Your 25 favorites';
    }
    const index = navigation.indexOf(selected);
    document.querySelector('#previous').href = studyUrl(navigation[(index + navigation.length - 1) % navigation.length].id);
    document.querySelector('#next').href = studyUrl(navigation[(index + 1) % navigation.length].id);
    document.querySelector('#position').textContent = `${index + 1} of ${navigation.length}`;
    await image.decode();
  } else {
    let family = query.get('filter') === 'favorites' ? 'favorites' : 'all';
    for (const button of document.querySelectorAll('[data-family]')) button.setAttribute('aria-pressed', String(button.dataset.family === family));
    const search = document.querySelector('#search');
    const refresh = () => showCards(studies, family, search.value.trim());
    search.addEventListener('input', refresh);
    refresh();
    for (const button of document.querySelectorAll('[data-family]')) button.addEventListener('click', () => {
      for (const b of document.querySelectorAll('[data-family]')) b.setAttribute('aria-pressed', String(b === button));
      family = button.dataset.family;
      refresh();
    });
  }
  document.querySelector('#status').hidden = true;
  document.body.dataset.ready = 'true';
}
load().catch(error => { document.querySelector('#status').textContent = error.message; });
