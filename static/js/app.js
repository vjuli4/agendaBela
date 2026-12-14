/* AgendaBela — comportamentos da interface (JS puro, sem dependências além do HTMX) */
(() => {
  "use strict";

  const $ = (sel, raiz = document) => raiz.querySelector(sel);
  const $$ = (sel, raiz = document) => [...raiz.querySelectorAll(sel)];
  const pronto = (fn) =>
    document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", fn) : fn();

  /* ---- Copiar texto: <button data-copiar="#id-do-campo"> ---- */
  document.addEventListener("click", async (e) => {
    const botao = e.target.closest("[data-copiar]");
    if (!botao) return;
    const alvo = $(botao.dataset.copiar);
    if (!alvo) return;
    const texto = alvo.value ?? alvo.textContent;
    try {
      await navigator.clipboard.writeText(texto);
    } catch {
      alvo.select?.();
      document.execCommand("copy");
    }
    const original = botao.textContent;
    botao.textContent = "Copiado";
    setTimeout(() => (botao.textContent = original), 1800);
  });

  /* ---- Formulários:
         data-confirmar="texto"  pede confirmação antes de enviar
         data-recarrega          (form com target=_blank) recarrega o painel depois do envio
         data-uma-vez            bloqueia clique duplo ---- */
  document.addEventListener("submit", (e) => {
    const f = e.target;
    if (f.dataset.confirmar && !confirm(f.dataset.confirmar)) {
      e.preventDefault();
      return;
    }
    if (f.hasAttribute("data-recarrega")) setTimeout(() => location.reload(), 1200);
    if (f.hasAttribute("data-uma-vez")) {
      $$("button:not([type=button])", f).forEach((b) => {
        b.dataset.texto = b.textContent;
        b.disabled = true;
        b.textContent = "Enviando…";
      });
    }
  });

  /* ---- Máscara de telefone: (84) 99999-9999 ---- */
  const mascarar = (el) => {
    let d = el.value.replace(/\D/g, "").slice(0, 11);
    if (d.length > 6) {
      d = d.length > 10
        ? `(${d.slice(0, 2)}) ${d.slice(2, 7)}-${d.slice(7)}`
        : `(${d.slice(0, 2)}) ${d.slice(2, 6)}-${d.slice(6)}`;
    } else if (d.length > 2) {
      d = `(${d.slice(0, 2)}) ${d.slice(2)}`;
    } else if (d.length) {
      d = `(${d}`;
    }
    el.value = d;
  };
  document.addEventListener("input", (e) => {
    if (e.target.matches("[data-mask=telefone]")) mascarar(e.target);
  });

  /* ---- Endereço (slug) sugerido a partir do nome do negócio ---- */
  const slugify = (s) =>
    s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
      .replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");

  /* ---- Mostrar/ocultar blocos por checkbox:
         data-oculta="#seletor"  esconde quando marcado
         data-mostra="#seletor"  mostra quando marcado ---- */
  const aplicarAlternancia = (cb) => {
    if (cb.dataset.oculta) $$(cb.dataset.oculta).forEach((el) => (el.hidden = cb.checked));
    if (cb.dataset.mostra) $$(cb.dataset.mostra).forEach((el) => (el.hidden = !cb.checked));
  };

  /* ---- Avisos: somem sozinhos ou ao toque ---- */
  $$(".msg").forEach((m) => {
    m.addEventListener("click", () => m.remove());
    setTimeout(() => m.remove(), 7000);
  });

  /* ---- Página pública: resumo, botão e primeiro dia disponível ---- */
  const form = $("[data-agendar]");
  const sincronizar = () => {
    if (!form) return;
    const botao = $("[data-enviar]", form);
    const resumo = $("#resumo", form);
    const servico = $("input[name=servico]:checked", form);
    const dia = $("input[name=data]:checked", form);
    const horario = $("input[name=inicio]:checked", form);
    botao.disabled = !horario;
    if (!resumo) return;
    resumo.textContent = horario && servico && dia
      ? `${servico.dataset.nome}, ${dia.dataset.label} às ${horario.dataset.hora}`
      : "Escolha um horário para continuar";
  };

  pronto(() => {
    $$("[data-mask=telefone]").forEach((el) => el.value && mascarar(el));

    $$("[data-slug-de]").forEach((slug) => {
      const origem = $(slug.dataset.slugDe);
      let manual = slug.value !== "";
      slug.addEventListener("input", () => (manual = true));
      origem?.addEventListener("input", () => {
        if (!manual) slug.value = slugify(origem.value);
      });
    });

    $$("[data-oculta], [data-mostra]").forEach((cb) => {
      cb.addEventListener("change", () => aplicarAlternancia(cb));
      aplicarAlternancia(cb);
    });

    if (!form) return;
    form.addEventListener("change", sincronizar);
    document.body.addEventListener("htmx:afterSwap", sincronizar);
    sincronizar();

    // Seleciona o primeiro dia com atendimento para já mostrar horários
    if (!$("input[name=data]:checked", form)) {
      const primeiro = $("input[name=data]:not(:disabled)", form);
      if (primeiro) {
        primeiro.checked = true;
        const faixa = primeiro.closest(".dias");
        if (faixa) faixa.scrollLeft = Math.max(0, primeiro.closest("label").offsetLeft - 16);
        primeiro.dispatchEvent(new Event("change", { bubbles: true }));
      }
    }
  });

  // Voltar pelo histórico do navegador: reabilita botões travados
  window.addEventListener("pageshow", (e) => {
    if (!e.persisted) return;
    $$("[data-uma-vez] button").forEach((b) => {
      b.disabled = false;
      if (b.dataset.texto) b.textContent = b.dataset.texto;
    });
    sincronizar();
  });
})();
