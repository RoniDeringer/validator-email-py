(() => {
      const API_ENDPOINT = "api/process-email";
  const MAX_FILE_BYTES = 10 * 1024 * 1024;

  const form = document.getElementById("emailForm");
  const tabArquivo = document.getElementById("tabArquivo");
  const tabTexto = document.getElementById("tabTexto");
  const painelArquivo = document.getElementById("painelArquivo");
  const painelTexto = document.getElementById("painelTexto");
  const dropzone = document.getElementById("dropzone");
  const emailFile = document.getElementById("emailFile");
  const fileMeta = document.getElementById("fileMeta");
  const emailText = document.getElementById("emailText");
  const textCount = document.getElementById("textCount");
  const statusArea = document.getElementById("statusArea");
  const errorArea = document.getElementById("errorArea");
  const submitBtn = document.getElementById("submitBtn");
  const clearBtn = document.getElementById("clearBtn");
  const apiEndpointLabel = document.getElementById("apiEndpointLabel");
  const historyList = document.getElementById("historyList");
  const historyEmpty = document.getElementById("historyEmpty");

  apiEndpointLabel.textContent = API_ENDPOINT;

  let droppedFile = null;

  const setError = (message) => {
    if (!message) {
      errorArea.classList.add("is-hidden");
      errorArea.textContent = "";
      return;
    }
    errorArea.textContent = message;
    errorArea.classList.remove("is-hidden");
  };

  const setStatus = (message) => {
    statusArea.textContent = message || "";
  };

  const isFileProtocol = () => window.location.protocol === "file:";

  const endpointUrl = () => (isFileProtocol() ? "(file://)" + API_ENDPOINT : new URL(API_ENDPOINT, window.location.href).toString())

  const explainBackendFailure = (rawMessage) => {
    const msg = String(rawMessage || "");
    const url = endpointUrl();

    if (isFileProtocol()) {
      return (
        `Não foi possível chamar o backend em ${url} porque esta página foi aberta via file://. ` +
        `Abra pelo servidor (ex.: http://localhost:8000) para habilitar a integração.`
      );
    }

    if (msg.includes("Failed to fetch")) {
      return (
        `Falha ao conectar no backend em ${url}. ` +
        `Verifique se o servidor está rodando (uvicorn) e se você abriu a aplicação pelo mesmo host/porta (http://localhost:8000).`
      );
    }

    return `Falha ao chamar o backend em ${url}: ${msg}`;
  };

  const setMode = (mode) => {
    const isFile = mode === "file";
    tabArquivo.classList.toggle("is-active", isFile);
    tabTexto.classList.toggle("is-active", !isFile);
    tabArquivo.setAttribute("aria-selected", String(isFile));
    tabTexto.setAttribute("aria-selected", String(!isFile));
    painelArquivo.classList.toggle("is-hidden", !isFile);
    painelTexto.classList.toggle("is-hidden", isFile);
    form.dataset.mode = mode;
    setError("");
    setStatus("");
  };

  const formatBytes = (bytes) => {
    const units = ["B", "KB", "MB", "GB"];
    let value = bytes;
    let unitIndex = 0;
    while (value >= 1024 && unitIndex < units.length - 1) {
      value /= 1024;
      unitIndex += 1;
    }
    return `${value.toFixed(unitIndex === 0 ? 0 : 1)} ${units[unitIndex]}`;
  };

  const fileToPreviewText = async (file) => {
    if (!file) return "";
    if (!/\\.txt$/i.test(file.name) && file.type !== "text/plain") return "";
    return await file.text();
  };

  const getHistory = () => {
    try {
      return JSON.parse(localStorage.getItem("email_ai_history") || "[]");
    } catch {
      return [];
    }
  };

  const saveHistory = (items) => {
    localStorage.setItem("email_ai_history", JSON.stringify(items.slice(0, 10)));
  };

  const upsertHistory = (entry) => {
    const items = getHistory();
    const next = [entry, ...items.filter((it) => it.id !== entry.id)];
    saveHistory(next);
  };

  const renderHistory = () => {
    const items = getHistory();
    historyList.innerHTML = "";
    historyEmpty.style.display = items.length ? "none" : "block";
    for (const item of items) {
      const li = document.createElement("li");
      li.className = "history__item";

      const top = document.createElement("div");
      top.className = "history__top";

      const title = document.createElement("p");
      title.className = "history__title";
      title.textContent = item.subject ? item.subject : item.inputSummary || "Email analisado";

      const pill = document.createElement("span");
      pill.className = `pill ${item.category === "Produtivo" ? "pill--ok" : "pill--warn"}`;
      pill.textContent = item.category || "—";

      top.append(title, pill);

      const meta = document.createElement("div");
      meta.className = "history__meta";
      meta.textContent = new Date(item.createdAt).toLocaleString();

      const actions = document.createElement("div");
      actions.className = "dropzone__actions";

      const open = document.createElement("a");
      open.className = "button button--secondary";
      open.href = `results.html?id=${encodeURIComponent(item.id)}`;
      open.textContent = "Abrir";

      actions.append(open);

      li.append(top, meta, actions);
      historyList.append(li);
    }
  };

  const pickDemoClassification = (text) => {
    const normalized = (text || "").toLowerCase();
    const productiveSignals = [
      "status",
      "andamento",
      "protocolo",
      "chamado",
      "suporte",
      "erro",
      "falha",
      "não consigo",
      "nao consigo",
      "acesso",
      "senha",
      "bloqueio",
      "requis",
      "anexo",
      "atualiza",
      "urgente",
      "dúvida",
      "duvida",
    ];
    const unproductiveSignals = ["feliz natal", "parabéns", "parabens", "obrigado", "obrigada", "agrade", "bom dia"];

    const hasProductive = productiveSignals.some((s) => normalized.includes(s));
    const hasUnproductive = unproductiveSignals.some((s) => normalized.includes(s));

    if (hasProductive && !hasUnproductive) return "Produtivo";
    if (hasUnproductive && !hasProductive) return "Improdutivo";
    return normalized.length > 220 ? "Produtivo" : "Improdutivo";
  };

  const buildDemoReply = (category, subject) => {
    if (category === "Produtivo") {
      return (
        `Olá! Obrigado pelo contato.\\n\\n` +
        `Recebemos sua solicitação${subject ? ` sobre "${subject}"` : ""} e vamos verificar.\\n` +
        `Se possível, envie o número de protocolo/chamado (se houver) e mais detalhes (erro, prints, horário, ambiente).\\n\\n` +
        `Atenciosamente,\\nEquipe de Suporte`
      );
    }
    return (
      `Olá! Muito obrigado pela mensagem.\\n\\n` +
      `Ficamos à disposição caso precise de suporte ou tenha alguma solicitação.\\n\\n` +
      `Atenciosamente,\\nEquipe de Atendimento`
    );
  };

  const processEmail = async ({ mode, file, text, subject, from }) => {
    const payload = new FormData();
    payload.append("source", mode);
    if (subject) payload.append("subject", subject);
    if (from) payload.append("from", from);
    if (mode === "file") payload.append("file", file);
    if (mode === "text") payload.append("text", text);

    const response = await fetch(API_ENDPOINT, {
      method: "POST",
      body: payload,
      headers: { Accept: "application/json" },
    });

        if (!response.ok) {
      const body = await response.text().catch(() => "");
      const ct = response.headers.get("content-type") || "";

      if (response.status === 404) {
        const looksLikeApache = body.includes("Apache/") || body.includes("<address>Apache");
        const hint = looksLikeApache
          ? "Você está abrindo o front no Apache (XAMPP). Inicie o backend FastAPI em http://localhost:8000 (ou configure proxy no Apache) e tente novamente."
          : "Endpoint não encontrado no backend. Verifique se o servidor correto está rodando e a URL do endpoint está certa.";
        throw new Error(`Falha no backend (404). ${hint}`);
      }

      if (ct.includes("text/html") && body.includes("<title>")) {
        throw new Error(`Falha no backend (${response.status}). Resposta HTML inesperada (possível proxy/servidor errado).`);
      }

      throw new Error(`Falha no backend (${response.status}). ${body}`.trim());
    }

    const data = await response.json();
    if (!data || typeof data.category !== "string" || typeof data.reply !== "string") {
      throw new Error("Resposta do backend inválida: esperado { category, reply }.");
    }
    return data;
  };

  const goToResult = (entry) => {
    upsertHistory(entry);
    sessionStorage.setItem("email_ai_last_result_id", entry.id);
    window.location.href = `results.html?id=${encodeURIComponent(entry.id)}`;
  };

  const validate = async (mode) => {
    if (mode === "file") {
      const file = emailFile.files?.[0] || droppedFile;
      if (!file) return { ok: false, message: "Selecione um arquivo .txt ou .pdf." };
      if (file.size > MAX_FILE_BYTES) return { ok: false, message: `Arquivo acima de ${formatBytes(MAX_FILE_BYTES)}.` };
      const isTxt = /\\.txt$/i.test(file.name) || file.type === "text/plain";
      const isPdf = /\\.pdf$/i.test(file.name) || file.type === "application/pdf";
      if (!isTxt && !isPdf) return { ok: false, message: "Formato inválido. Use .txt ou .pdf." };
      return { ok: true, file };
    }

    const text = (emailText.value || "").trim();
    if (!text) return { ok: false, message: "Cole o texto do email para processar." };
    if (text.length < 20) return { ok: false, message: "O texto parece curto demais. Cole o email completo." };
    return { ok: true, text };
  };

  const updateTextCount = () => {
    const n = (emailText.value || "").length;
    textCount.textContent = `${n.toLocaleString("pt-BR")} caracteres`;
  };

  const setSelectedFile = async (file) => {
    if (!file) {
      fileMeta.textContent = "";
      return;
    }

    const isTxt = /\\.txt$/i.test(file.name) || file.type === "text/plain";
    const isPdf = /\\.pdf$/i.test(file.name) || file.type === "application/pdf";
    if (!isTxt && !isPdf) {
      fileMeta.textContent = "Formato inválido. Use .txt ou .pdf.";
      return;
    }

    const base = `${file.name} • ${formatBytes(file.size)}`;
    if (isPdf) {
      fileMeta.textContent = `${base} • PDF`;
      return;
    }

    const previewText = (await fileToPreviewText(file)).trim();
    const snippet = previewText
      ? `${previewText.slice(0, 140).replace(/\\s+/g, " ")}${previewText.length > 140 ? "…" : ""}`
      : "";
    fileMeta.textContent = snippet ? `${base} • Preview: ${snippet}` : base;
  };

  const clearAll = () => {
    droppedFile = null;
    form.reset();
    emailFile.value = "";
    fileMeta.textContent = "";
    updateTextCount();
    setError("");
    setStatus("");
    setMode("file");
  };

  tabArquivo.addEventListener("click", () => setMode("file"));
  tabTexto.addEventListener("click", () => setMode("text"));
  emailText.addEventListener("input", updateTextCount);
  clearBtn.addEventListener("click", clearAll);

  emailFile.addEventListener("change", async () => {
    droppedFile = null;
    await setSelectedFile(emailFile.files?.[0]);
  });

  dropzone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      emailFile.click();
    }
  });

  const handleDrop = async (e) => {
    e.preventDefault();
    dropzone.classList.remove("is-over");
    const file = e.dataTransfer?.files?.[0];
    if (!file) return;
    droppedFile = file;
    emailFile.value = "";
    await setSelectedFile(file);
    setMode("file");
  };

  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("is-over");
  });
  dropzone.addEventListener("dragleave", () => dropzone.classList.remove("is-over"));
  dropzone.addEventListener("drop", handleDrop);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    setError("");
    const mode = form.dataset.mode || "file";

    const subject = (document.getElementById("subject").value || "").trim();
    const from = (document.getElementById("from").value || "").trim();

    const check = await validate(mode);
    if (!check.ok) {
      setError(check.message);
      return;
    }


    // Se abriu via file://, evitamos tentar chamar o backend (vai dar Failed to fetch).
    // Também evitamos PDF nesse modo (o conteúdo só é extraído no backend).
    if (isFileProtocol()) {
      if (mode === "file") {
        const selected = check.file || emailFile.files?.[0] || droppedFile;
        const isPdf = selected && (/\.pdf$/i.test(selected.name) || selected.type === "application/pdf");
        if (isPdf) {
          setError("PDF só pode ser processado via backend. Abra a aplicação em http://localhost:8000.");
          return;
        }
      }

      setStatus("Modo demo (file://): processando localmente…");

      const modeText =
        mode === "text"
          ? (emailText.value || "").trim()
          : await fileToPreviewText(check.file || droppedFile).catch(() => "");

      const category = pickDemoClassification(modeText);
      const reply = buildDemoReply(category, subject);
      const explained = "Executando em modo demo porque a página foi aberta via file://. Para usar o backend, abra http://localhost:8000.";

      const id = crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(16).slice(2)}`;
      const entry = {
        id,
        createdAt: Date.now(),
        subject,
        from,
        category,
        reply,
        confidence: null,
        provider: "frontend-demo",
        demo: true,
        requestId: null,
        trace: ["frontend: file:// detectado", "frontend: backend ignorado", "frontend: fallback demo"],
        debug: { explained, mode, endpoint: API_ENDPOINT, protocol: window.location.protocol },
        inputSummary: mode === "text" ? modeText.slice(0, 240) : (check.file || droppedFile)?.name,
        inputText: modeText,
        error: explained,
      };

      goToResult(entry);
      return;
    }
    submitBtn.disabled = true;
    clearBtn.disabled = true;
    setStatus("Processando…");

    console.groupCollapsed(`[email-ai] submit -> ${endpointUrl()}`);
    console.log("mode", mode);
    console.log("subject", subject || "(vazio)");
    console.log("from", from || "(vazio)");
    if (mode === "file") {
      const f = check.file || emailFile.files?.[0] || droppedFile;
      console.log("file", f ? { name: f.name, size: f.size, type: f.type } : null);
    } else {
      console.log("text_chars", (emailText.value || "").length);
    }
    console.groupEnd();
    try {
      const file = check.file || null;
      const text = check.text || "";
      const apiResult = await processEmail({ mode, file, text, subject, from });

      const id = crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(16).slice(2)}`;
      const entry = {
        id,
        createdAt: Date.now(),
        subject,
        from,
        category: apiResult.category,
        reply: apiResult.reply,
        confidence: typeof apiResult.confidence === "number" ? apiResult.confidence : null,
        provider: typeof apiResult.provider === "string" ? apiResult.provider : "local",

        demo: Boolean(apiResult.demo),

        requestId: typeof apiResult.request_id === "string" ? apiResult.request_id : null,

        trace: Array.isArray(apiResult.trace) ? apiResult.trace : null,

        debug: apiResult && typeof apiResult.debug === "object" ? apiResult.debug : null,
        inputSummary: mode === "text" ? text.slice(0, 240) : file?.name,
        inputText: mode === "text" ? text : "",
      };

      console.groupCollapsed(`[email-ai] backend result ${entry.requestId || entry.id}`);


      console.log("result", apiResult);


      console.groupEnd();



      goToResult(entry);


      return;
    } catch (err) {
      const message = err instanceof Error ? err.message : String(err);
      const explained = explainBackendFailure(message);
      setStatus("Falha ao chamar backend. Usando modo demonstração.");

      const modeText =
        mode === "text"
          ? (emailText.value || "").trim()
          : await fileToPreviewText(emailFile.files?.[0] || droppedFile).catch(() => "");

      const category = pickDemoClassification(modeText);
      const reply = buildDemoReply(category, subject);

      const id = crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(16).slice(2)}`;
      const entry = {
        id,
        createdAt: Date.now(),
        subject,
        from,
        category,
        reply,
        confidence: null,
        provider: "frontend-demo",
        demo: true,
        requestId: null,
        trace: ["frontend: tentativa backend -> " + endpointUrl(), "frontend: erro -> " + explained, "frontend: fallback demo"],
        debug: { error: message, explained, mode, endpoint: endpointUrl(), protocol: window.location.protocol },
        inputSummary: mode === "text" ? modeText.slice(0, 240) : (emailFile.files?.[0] || droppedFile)?.name,
        inputText: modeText,
        error: explained,
      };

      goToResult(entry);
    } finally {
      submitBtn.disabled = false;
      clearBtn.disabled = false;
    }
  });

  setMode("file");
  updateTextCount();
  renderHistory();
})();



















