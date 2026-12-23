const all = (selector, root = document) => Array.from(root.querySelectorAll(selector));
const tabs = all('[data-tab]');
function select(target, app) {
  const current = tabs.find(tab => tab.dataset.tab === target) || tabs[0];
  const panel = all('[data-target]').find(el => el.dataset.target === current.dataset.tab);
  tabs.forEach(tab => tab.setAttribute('aria-pressed', tab === current));
  all('.workspaces i').forEach((dot, i) => dot.classList.toggle('selected', i === tabs.indexOf(current)));
  all('[data-target]').forEach(el => el.classList.toggle('current', el === panel));
  const buttons = all('[data-app]', panel);
  const choice = buttons.find(el => el.dataset.app === app) || buttons[0];
  buttons.forEach(el => el.setAttribute('aria-pressed', el === choice));
  all('article', panel).forEach(el => el.hidden = el.dataset.panel !== choice.dataset.app);
  choice.parentNode.scrollLeft = choice.offsetLeft - buttons[0].offsetLeft;
}
function route() { select(...location.hash.slice(1).split('/')); }
tabs.forEach(tab => tab.onclick = () => {
  const app = document.querySelector('.current [data-app][aria-pressed=true]');
  location.hash = tab.dataset.tab + '/' + app.dataset.app;
});
all('[data-app]').forEach(el => el.onclick = () => {
  location.hash = el.closest('section').dataset.target + '/' + el.dataset.app;
});
all('.setup').forEach(el => el.onclick = () => el.closest('section').querySelector('dialog').showModal());
all('.copy').forEach(el => el.onclick = async () => {
  const text = el.previousElementSibling;
  try {
    await navigator.clipboard.writeText(text.textContent);
    el.textContent = 'Copied';
  } catch {
    window.getSelection().selectAllChildren(text);
    el.textContent = 'Selected';
  }
  setTimeout(() => el.textContent = 'Copy', 1600);
});
document.querySelector('#theme').onclick = event => {
  event.currentTarget.textContent = document.documentElement.classList.toggle('light') ? '☾' : '☼';
};
window.addEventListener('hashchange', route);
route();
