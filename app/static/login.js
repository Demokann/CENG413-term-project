(function () {
  "use strict";
  var input = document.getElementById("password");
  var toggle = document.getElementById("toggle-password");
  if (!input || !toggle) return;
  var showIcon = toggle.querySelector(".icon-show");
  var hideIcon = toggle.querySelector(".icon-hide");
  var showLabel = toggle.getAttribute("data-show");
  var hideLabel = toggle.getAttribute("data-hide");

  toggle.addEventListener("click", function () {
    var reveal = input.type === "password";
    input.type = reveal ? "text" : "password";
    showIcon.hidden = reveal;
    hideIcon.hidden = !reveal;
    toggle.setAttribute("aria-pressed", String(reveal));
    toggle.setAttribute("aria-label", reveal ? hideLabel : showLabel);
  });
})();
