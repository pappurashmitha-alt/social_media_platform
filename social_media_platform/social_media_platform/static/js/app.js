/* Orbit — small progressive-enhancement helpers. Everything still works without JS. */
(function () {
  "use strict";

  var MAX_IMAGE_BYTES = 5 * 1024 * 1024;

  /* ---------------------------------------------------------- toasts */
  function toastContainer() {
    var el = document.getElementById("toasts");
    if (!el) {
      el = document.createElement("div");
      el.id = "toasts";
      el.className = "toasts";
      document.body.appendChild(el);
    }
    return el;
  }

  function dismiss(toast) {
    toast.classList.add("leaving");
    setTimeout(function () { toast.remove(); }, 260);
  }

  function showToast(text, kind) {
    var t = document.createElement("div");
    t.className = "toast toast-" + (kind || "success");
    var span = document.createElement("span");
    span.textContent = text;
    t.appendChild(span);
    toastContainer().appendChild(t);
    setTimeout(function () { dismiss(t); }, 3200);
  }

  document.querySelectorAll(".toast").forEach(function (t) {
    setTimeout(function () { dismiss(t); }, 4200);
  });

  document.addEventListener("click", function (e) {
    var x = e.target.closest(".toast-x");
    if (x) dismiss(x.closest(".toast"));
  });

  /* ---------------------------------------------------------- AJAX posts */
  function postForm(form) {
    return fetch(form.action, {
      method: "POST",
      body: new FormData(form),
      headers: { "X-Requested-With": "XMLHttpRequest" },
      credentials: "same-origin"
    }).then(function (res) {
      if (!res.ok || !(res.headers.get("content-type") || "").includes("json")) {
        throw new Error("Request failed");
      }
      return res.json();
    });
  }

  document.addEventListener("submit", function (e) {
    var form = e.target;

    /* confirm dialogs */
    if (form.dataset.confirm && !window.confirm(form.dataset.confirm)) {
      e.preventDefault();
      return;
    }

    /* likes */
    if (form.classList.contains("like-form")) {
      e.preventDefault();
      var btn = form.querySelector(".like-btn");
      postForm(form).then(function (data) {
        btn.classList.toggle("is-liked", data.liked);
        btn.setAttribute("aria-pressed", data.liked ? "true" : "false");
        btn.querySelector("[data-like-count]").textContent = data.count;
        if (data.liked) {
          btn.classList.remove("pop");
          void btn.offsetWidth;
          btn.classList.add("pop");
        }
      }).catch(function () { form.submit(); });
      return;
    }

    /* follow / unfollow */
    if (form.classList.contains("follow-form")) {
      e.preventDefault();
      var fbtn = form.querySelector("[data-follow-btn]");
      fbtn.disabled = true;
      postForm(form).then(function (data) {
        fbtn.disabled = false;
        fbtn.textContent = data.following ? "Following" : "Follow";
        fbtn.classList.toggle("btn-primary", !data.following);
        fbtn.classList.toggle("btn-outline", data.following);
        fbtn.classList.toggle("is-following", data.following);
        document.querySelectorAll("[data-followers-count]").forEach(function (el) {
          el.textContent = data.followers_count;
        });
        showToast(data.following ? "Following" : "Unfollowed", "success");
      }).catch(function () { form.submit(); });
    }
  });

  /* ---------------------------------------------------------- copy link */
  document.addEventListener("click", function (e) {
    var btn = e.target.closest("[data-copy-path]");
    if (!btn) return;
    var url = window.location.origin + btn.dataset.copyPath;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(function () {
        showToast("Link copied");
      }, function () { window.prompt("Copy this link:", url); });
    } else {
      window.prompt("Copy this link:", url);
    }
  });

  /* ---------------------------------------------------------- dropdown menus */
  document.addEventListener("click", function (e) {
    document.querySelectorAll("details.menu[open]").forEach(function (d) {
      if (!d.contains(e.target)) d.removeAttribute("open");
    });
  });

  /* ---------------------------------------------------------- composer / post form */
  function autosize(ta) {
    ta.style.height = "auto";
    ta.style.height = Math.min(ta.scrollHeight, 280) + "px";
  }

  document.querySelectorAll("[data-composer]").forEach(function (root) {
    var ta = root.querySelector("textarea");
    var counter = root.querySelector("[data-counter]");
    var fileInput = root.querySelector("[data-image-input]");
    var preview = root.querySelector("[data-preview]");
    var submit = root.querySelector("[data-submit]");
    var removeBtn = root.querySelector("[data-remove-preview]");
    var existing = !!root.querySelector(".current-image");
    var limit = ta ? parseInt(ta.getAttribute("maxlength") || "500", 10) : 500;

    function refresh() {
      var len = ta ? ta.value.length : 0;
      if (counter) {
        counter.textContent = len + " / " + limit;
        counter.classList.toggle("warn", len > limit - 40);
      }
      if (submit) {
        var hasImage = (fileInput && fileInput.files && fileInput.files.length > 0) || existing;
        submit.disabled = !(ta && ta.value.trim().length) && !hasImage;
      }
      if (ta && ta.hasAttribute("data-autosize")) autosize(ta);
    }

    if (ta) ta.addEventListener("input", refresh);

    if (fileInput && preview) {
      fileInput.addEventListener("change", function () {
        var file = fileInput.files[0];
        if (!file) { preview.hidden = true; refresh(); return; }
        if (file.size > MAX_IMAGE_BYTES) {
          showToast("Image must be 5 MB or smaller.", "error");
          fileInput.value = "";
          preview.hidden = true;
          refresh();
          return;
        }
        var img = preview.querySelector("img");
        img.src = URL.createObjectURL(file);
        preview.hidden = false;
        refresh();
      });
    }

    if (removeBtn) {
      removeBtn.addEventListener("click", function () {
        fileInput.value = "";
        preview.hidden = true;
        refresh();
      });
    }

    refresh();
  });

  /* ---------------------------------------------------------- generic textarea counters (profile bio etc.) */
  document.querySelectorAll(".field textarea[maxlength]").forEach(function (ta) {
    if (ta.closest("[data-composer]")) return;
    var counter = document.createElement("div");
    counter.className = "field-foot";
    counter.innerHTML = '<span class="counter"></span>';
    ta.insertAdjacentElement("afterend", counter);
    var span = counter.firstChild;
    var max = parseInt(ta.getAttribute("maxlength"), 10);
    function update() {
      span.textContent = ta.value.length + " / " + max;
      span.classList.toggle("warn", ta.value.length > max - 20);
    }
    ta.addEventListener("input", update);
    update();
  });

  /* ---------------------------------------------------------- comment box: Enter submits, Shift+Enter = newline */
  document.querySelectorAll(".comment-form textarea").forEach(function (ta) {
    ta.addEventListener("keydown", function (e) {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        if (ta.value.trim()) ta.form.submit();
      }
    });
  });

  /* ---------------------------------------------------------- profile image previews */
  document.querySelectorAll("input[data-preview-bg]").forEach(function (input) {
    input.addEventListener("change", function () {
      var file = input.files[0];
      var target = document.querySelector(input.dataset.previewBg);
      if (!file || !target) return;
      if (file.size > MAX_IMAGE_BYTES) {
        showToast("Image must be 5 MB or smaller.", "error");
        input.value = "";
        return;
      }
      target.style.backgroundImage = "url('" + URL.createObjectURL(file) + "')";
      if (target.classList.contains("avatar")) target.textContent = "";
    });
  });
})();

/* demo account chips on the login page */
document.querySelectorAll("[data-demo-user]").forEach(function (chip) {
  chip.addEventListener("click", function () {
    var u = document.getElementById("id_username"), p = document.getElementById("id_password");
    if (u) u.value = chip.dataset.demoUser;
    if (p) { p.value = "Pass@1234"; p.focus(); }
  });
});
