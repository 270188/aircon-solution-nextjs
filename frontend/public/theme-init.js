// Con JavaScript activo se oculta el texto de respaldo para buscadores (evita que se vea al abrir).
document.documentElement.classList.add('js');
// Aplica el tema guardado (claro/oscuro) antes de pintar la página para evitar parpadeo.
try {
  var t = localStorage.getItem('acs-theme') || 'light';
  document.documentElement.dataset.theme = t;
} catch (e) {}
