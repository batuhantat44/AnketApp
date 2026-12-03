(function () {
  var root = document.getElementById("poll-vote");
  if (!root) return;

  var buttons = root.querySelectorAll(".option-btn");
  var message = document.getElementById("vote-message");
  var totalEl = document.getElementById("vote-total");
  var showButton = document.getElementById("show-results");
  var csrf = root.dataset.csrf;
  var state = { myVote: null, showResults: false };

  function setMessage(text) {
    message.textContent = text || "";
  }

  function render(data) {
    state.myVote = data.my_vote;
    var visible = state.myVote !== null || state.showResults;
    var byId = {};
    data.options.forEach(function (option) {
      byId[option.id] = option;
    });

    buttons.forEach(function (button) {
      var option = byId[button.dataset.optionId];
      if (!option) return;
      var bar = button.querySelector(".option-bar");
      var stat = button.querySelector(".option-stat");
      bar.style.width = visible ? option.percent + "%" : "0";
      stat.textContent = visible ? option.percent + "% · " + option.count + " oy" : "";
      button.classList.toggle("chosen", option.id === state.myVote);
      button.disabled = state.myVote !== null || root.dataset.active !== "1";
    });

    totalEl.textContent = visible ? "Toplam " + data.total + " oy" : "";
    showButton.hidden = visible;
  }

  function request(url, options) {
    return fetch(url, options).then(function (response) {
      return response.json().then(function (data) {
        return { ok: response.ok, status: response.status, data: data };
      });
    });
  }

  function loadResults() {
    return request(root.dataset.resultsUrl, { credentials: "same-origin" }).then(function (result) {
      if (result.ok) render(result.data);
    });
  }

  function vote(optionId) {
    setMessage("");
    request(root.dataset.voteUrl, {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
      body: JSON.stringify({ option_id: optionId }),
    })
      .then(function (result) {
        if (result.ok) {
          render(result.data);
          return;
        }
        setMessage(result.data.error || "Bir hata oluştu.");
        if (result.status === 409) return loadResults();
      })
      .catch(function () {
        setMessage("Bağlantı hatası, tekrar dene.");
      });
  }

  buttons.forEach(function (button) {
    button.addEventListener("click", function () {
      if (state.myVote === null) vote(parseInt(button.dataset.optionId, 10));
    });
  });

  showButton.addEventListener("click", function () {
    state.showResults = true;
    loadResults();
  });

  loadResults();
})();
