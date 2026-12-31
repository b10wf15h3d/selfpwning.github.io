/* Opens and closes the menu on small screens. */
document.querySelectorAll(".bar").forEach(function (bar) {
  var button = bar.querySelector(".mb");
  if (!button) return;
  function set(open) {
    bar.classList.toggle("open", open);
    button.setAttribute("aria-expanded", open);
    button.textContent = open ? "Close" : "Menu";
  }
  button.addEventListener("click", function () {
    set(!bar.classList.contains("open"));
  });
  document.addEventListener("click", function (e) {
    if (!bar.contains(e.target) || e.target.closest("a")) set(false);
  });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape" || !bar.classList.contains("open")) return;
    set(false);
    button.focus();
  });
});
