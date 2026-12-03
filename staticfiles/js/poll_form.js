(function () {
  var form = document.getElementById("poll-form");
  var container = document.getElementById("options");
  var addButton = document.getElementById("add-option");
  var min = parseInt(form.dataset.min, 10);
  var max = parseInt(form.dataset.max, 10);

  function rows() {
    return container.querySelectorAll(".option-row");
  }

  function refresh() {
    var count = rows().length;
    addButton.disabled = count >= max;
    rows().forEach(function (row) {
      row.querySelector(".remove-option").disabled = count <= min;
    });
  }

  addButton.addEventListener("click", function () {
    if (rows().length >= max) return;
    var row = rows()[0].cloneNode(true);
    row.querySelector("input").value = "";
    container.appendChild(row);
    row.querySelector("input").focus();
    refresh();
  });

  container.addEventListener("click", function (event) {
    var button = event.target.closest(".remove-option");
    if (!button || rows().length <= min) return;
    button.closest(".option-row").remove();
    refresh();
  });

  refresh();
})();
