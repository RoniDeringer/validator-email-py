(() => {
  const resultMeta = document.getElementById("resultMeta");
  const resultEmpty = document.getElementById("resultEmpty");
  const resultContent = document.getElementById("resultContent");
  const categoryPill = document.getElementById("categoryPill");
  const replyText = document.getElementById("replyText");
  const inputText = document.getElementById("inputText");
  const diagnosticText = document.getElementById("diagnosticText");
  const copyBtn = document.getElementById("copyBtn");
  const backLink = document.getElementById("backLink");
  const demoAlert = document.getElementById("demoAlert");

  const getHistory = () => {
    try {
      return JSON.parse(localStorage.getItem("email_ai_history") || "[]");
    } catch {
      return [];
    }
  };

  const qs = new URLSearchParams(window.location.search);
  const id = qs.get("id") || sessionStorage.getItem("email_ai_last_result_id");

  const history = getHistory();
  const item = history.find((it) => it.id === id) || null;

  if (!item) {
    resultEmpty.classList.remove("is-hidden");
    resultContent.classList.add("is-hidden");
    resultMeta.textContent = "";
    if (demoAlert) {
      demoAlert.classList.add("is-hidden");
      demoAlert.textContent = "";
    }
    return;
  }

  const createdAt = new Date(item.createdAt);
  const metaParts = [createdAt.toLocaleString()];
  if (item.provider) metaParts.push(String(item.provider));
  if (item.demo) metaParts.push("demo");
  if (typeof item.confidence === "number") metaParts.push("confiança " + Math.round(item.confidence * 100) + "%");
  if (item.requestId) metaParts.push("req " + String(item.requestId).slice(0, 8));
  resultMeta.textContent = metaParts.join(" • ");

  if (demoAlert) {
    if (item.demo) {
      const reasonText = item.error ? String(item.error) : "";
      const provider = item.provider ? String(item.provider) : "";

      if (provider === "frontend-demo" && reasonText.includes("file://")) {
        demoAlert.textContent = "Modo demo: você abriu a página via file://. Abra http://localhost:8000 para usar o backend.";
      } else if (provider === "frontend-demo") {
        demoAlert.textContent = "Falha ao conectar no backend. Resultado gerado no front (demo)." + (reasonText ? " (" + reasonText + ")" : "");
      } else {
        demoAlert.textContent = "Resultado gerado em modo demo (sem LLM / fallback)." + (reasonText ? " (" + reasonText + ")" : "");
      }

      demoAlert.classList.remove("is-hidden");
    } else {
      demoAlert.classList.add("is-hidden");
      demoAlert.textContent = "";
    }
  }

  const category = item.category || "—";
  categoryPill.textContent = category;
  categoryPill.classList.remove("pill--ok", "pill--warn", "pill--danger");
  categoryPill.classList.add(category === "Produtivo" ? "pill--ok" : "pill--warn");

  replyText.textContent = item.reply || "";
  inputText.textContent = item.inputText || item.inputSummary || "";

  if (diagnosticText) {
    const diag = {
      request_id: item.requestId || null,
      provider: item.provider || null,
      demo: Boolean(item.demo),
      category: item.category || null,
      confidence: typeof item.confidence === "number" ? item.confidence : null,
      debug: item.debug || null,
      trace: item.trace || null,
    };
    diagnosticText.textContent = JSON.stringify(diag, null, 2);
  }

  console.groupCollapsed(`[email-ai] resultado ${item.requestId || item.id}`);
  console.log("item", item);
  console.groupEnd();

  resultEmpty.classList.add("is-hidden");
  resultContent.classList.remove("is-hidden");

  const copyLabelEl = copyBtn.querySelector(".button__label");
  const setCopyLabel = (text) => {
    if (copyLabelEl) copyLabelEl.textContent = text;
    else copyBtn.textContent = text;
  };

  copyBtn.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(item.reply || "");
      setCopyLabel("Copiado!");
      setTimeout(() => setCopyLabel("Copiar resposta"), 1200);
    } catch {
      setCopyLabel("Falhou");
      setTimeout(() => setCopyLabel("Copiar resposta"), 1200);
    }
  });

  backLink.href = "./";
})();
