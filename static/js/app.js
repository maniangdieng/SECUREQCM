// Petits comportements partagés (aucune dépendance externe).
(() => {
  // Confirmation avant envoi : <form data-confirm="Message ?">
  document.addEventListener("submit", (event) => {
    const form = event.target;
    const message = form.getAttribute && form.getAttribute("data-confirm");
    if (message && !window.confirm(message)) event.preventDefault();
  });

  // Copier un code : <button data-copy="ABC123">
  document.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-copy]");
    if (!button) return;
    try {
      await navigator.clipboard.writeText(button.dataset.copy);
      const old = button.innerHTML;  // innerHTML : conserve l'icône des boutons ronds
      button.textContent = button.querySelector("svg") ? "✓" : "Copié ✓";
      button.title = "Copié";
      setTimeout(() => { button.innerHTML = old; }, 1500);
    } catch (e) { /* presse-papiers indisponible (HTTP non sécurisé) */ }
  });

  // Imprimer la page : <button data-print>
  document.addEventListener("click", (event) => {
    if (event.target.closest("[data-print]")) window.print();
  });

  // Ouvrir une modale : <button data-dialog="id-du-dialog">
  document.addEventListener("click", (event) => {
    const opener = event.target.closest("[data-dialog]");
    if (opener) document.getElementById(opener.dataset.dialog)?.showModal();
    const closer = event.target.closest("[data-close]");
    if (closer) closer.closest("dialog")?.close();
  });
  // Menu latéral : sur grand écran il se réduit en colonne d'icônes (choix mémorisé),
  // sur petit écran il s'ouvre par-dessus le contenu.
  const root = document.documentElement;
  const toggle = document.getElementById("drawerToggle");
  const scrim = document.getElementById("drawerScrim");
  const wide = window.matchMedia("(min-width: 1101px)");
  const closeDrawer = () => { root.classList.remove("drawer-open"); if (scrim) scrim.hidden = true; };
  if (toggle) {
    toggle.addEventListener("click", () => {
      if (wide.matches) {
        const rail = root.classList.toggle("drawer-rail");
        try { localStorage.setItem("sq-drawer", rail ? "rail" : "full"); } catch (e) { /* stockage indisponible */ }
      } else {
        const open = root.classList.toggle("drawer-open");
        if (scrim) scrim.hidden = !open;
      }
    });
  }
  if (scrim) scrim.addEventListener("click", closeDrawer);
  wide.addEventListener("change", closeDrawer);

  // Menus déroulants (<details> compte, « Créer », infos de classe) : se ferment au clic ailleurs ou avec Échap.
  const menus = () => document.querySelectorAll("details.account[open], details.create-menu[open], details.class-banner-info[open]");
  document.addEventListener("click", (event) => {
    menus().forEach((menu) => {
      if (!menu.contains(event.target) || event.target.closest(".menu button[data-dialog]")) menu.open = false;
    });
  });
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    menus().forEach((menu) => { menu.open = false; });
    closeDrawer();
  });

  // Mots de passe : un bouton « œil » affiche ou masque la saisie (œil fermé = masquée).
  const eyes = {
    password: '<path d="M3 9c2.4 3.3 5.4 5 9 5s6.6-1.7 9-5M12 14v4M7 12.8 5 16M17 12.8l2 3.2"/>',
    text: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  };
  document.querySelectorAll("input[type=password]").forEach((input) => {
    // Le bouton entre dans le <label> : on fixe le nom du champ pour qu'il ne soit pas lu avec.
    const label = input.labels[0];
    if (label) {
      const texts = [...label.childNodes].filter((node) => node.nodeType === Node.TEXT_NODE);
      input.setAttribute("aria-label", texts.map((node) => node.textContent).join("").trim());
      const help = label.querySelector(".help");
      if (help) { help.id = input.name + "-aide"; input.setAttribute("aria-describedby", help.id); }
    }
    const field = document.createElement("span");
    field.className = "pw-field";
    const button = document.createElement("button");
    button.type = "button";
    button.className = "icon-btn sm";
    const show = (visible) => {
      input.type = visible ? "text" : "password";
      button.title = visible ? "Masquer le mot de passe" : "Afficher le mot de passe";
      button.setAttribute("aria-label", button.title);
      button.innerHTML = `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" focusable="false">${eyes[input.type]}</svg>`;
    };
    input.spellcheck = false;  // mot de passe affiché : pas de correcteur orthographique
    input.autocapitalize = "off";
    input.replaceWith(field);
    field.append(input, button);
    show(false);
    button.addEventListener("click", () => show(input.type === "password"));
    // Remasqué à l'envoi, pour que le navigateur le traite toujours comme un mot de passe.
    input.form?.addEventListener("submit", () => show(false));
  });
})();
