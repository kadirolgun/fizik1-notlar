// Formülleri KaTeX ile çizer; yazdırırken gizli cevapları açar.
(function () {
  function ciz() {
    if (!window.renderMathInElement) return setTimeout(ciz, 40);
    renderMathInElement(document.body, {
      delimiters: [
        { left: "\\[", right: "\\]", display: true },
        { left: "$", right: "$", display: false }
      ],
      throwOnError: false
    });
    document.documentElement.classList.add("formul-hazir");
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ciz);
  else ciz();

  window.addEventListener("beforeprint", function () {
    document.querySelectorAll("details").forEach(function (d) { d.open = true; });
  });
})();
