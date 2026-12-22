const $ = (id) => document.getElementById(id);
const arabic = (text) => /[ء-ي]/.test(text);
const privateText =
  /(?:[\d٠-٩۰-۹][\s.-]*){4}|\S+@\S+|(?:password|passcode|pin|otp|card number|account number|كلمة السر|الرقم السري|رمز التحقق|الباسورد)\s*(?:is\b|:|=|هو|هي)\s*\S+/i;
const warning =
  "Remove private details and codes. / احذف البيانات الشخصية والأكواد";
async function analyze(text, previous = "") {
  if (privateText.test(text)) throw Error(warning);
  const response = await fetch("/analyze", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, previous }),
    signal: AbortSignal.timeout(45000),
  }).catch(() => {
    throw Error("Connection failed. Please try again. / حاول مرة أخرى");
  });
  const data = await response.json();
  if (!response.ok) throw Error(data.error || "Please try again.");
  return data;
}
const ask = $("ask");
if (ask) {
  if (location.pathname === "/help") sessionStorage.removeItem("context");
  ask.onsubmit = async (e) => {
    e.preventDefault();
    const button = ask.querySelector("button"),
      status = ask.querySelector("output");
    const text = ask.elements.text.value.trim();
    button.disabled = true;
    status.textContent = "Analyzing…";
    try {
      const data = await analyze(text, sessionStorage.getItem("context") || "");
      sessionStorage.removeItem("context");
      if (data.clarify) {
        if (!data.unsupported) sessionStorage.setItem("context", text);
        if (location.pathname != "/clarify") return location.assign("/clarify");
        status.textContent = arabic(text)
          ? "وضح المشكلة بكلمات بسيطة أو اختار قسم."
          : "Try describing one issue or choose a category below.";
        ask.elements.text.select();
      } else location.assign(data.url);
    } catch (error) {
      status.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  };
}
const chat = $("chat"),
  form = $("conversation"),
  log = $("messages");
let historyItems = JSON.parse(sessionStorage.getItem("floos") || "[]");
let pending = sessionStorage.getItem("followup") || "";
function openChat(open) {
  chat.hidden = !open;
  $("launch").setAttribute("aria-expanded", String(open));
  if (open) {
    form.elements.text.focus();
    log.scrollTop = log.scrollHeight;
  } else $("launch").focus();
}
$("launch").onclick = () => openChat(true);
$("closeChat").onclick = () => openChat(false);
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !chat.hidden) openChat(false);
});
function render() {
  log.replaceChildren();
  for (const item of historyItems) {
    const p = document.createElement("p");
    p.dir = "auto";
    p.textContent = item.text;
    if (item.mine) p.className = "mine";
    if (item.url && /^\/(?!\/)[a-z]/.test(item.url)) {
      const a = document.createElement("a");
      a.href = item.url;
      a.textContent = item.link + " →";
      p.append(a);
    }
    log.append(p);
  }
  log.scrollTop = log.scrollHeight;
}
function add(text, url, link, mine = false) {
  historyItems.push({ text, url, link, mine });
  historyItems = historyItems.slice(-20);
  sessionStorage.setItem("floos", JSON.stringify(historyItems));
  render();
}
function context(value) {
  pending = value;
  sessionStorage.setItem("followup", value);
}
function greet() {
  historyItems = [];
  context("");
  add(
    "Hi, I’m Floos! I can guide you to a service or match a banking issue. I can’t access accounts.\nأهلاً، أنا فلوس! احكيلي المشكلة من غير بيانات خاصة.",
  );
}
$("reset").onclick = greet;
if (historyItems.length) render();
else greet();
function general(text, ar) {
  const q = text
    .toLowerCase()
    .replace(/[?!؟.]/g, "")
    .trim();
  if (/^(hi|hello|hey|اهلا|أهلا|السلام عليكم|ازيك|مرحبا|help)$/.test(q))
    return [ar ? "أهلاً! إيه المشكلة اللي حصلت؟" : "Welcome! What happened?"];
  if (
    /who are you|what (is floos|do you do)|about|مين انت|انت مين|بتعمل ايه|إيه الموقع|ايه الموقع|عن الموقع/.test(
      q,
    )
  )
    return [
      ar
        ? "بنساعدك تحدد المشكلة والقسم المناسب. مش بننفذ معاملات."
        : "Floosak 3andena identifies banking issues and suggests support teams. We cannot perform banking operations.",
      "/about",
      ar ? "عن الموقع" : "About us",
    ];
  const routes = [
    ["home|الرئيسية", "/", "Home", "الرئيسية"],
    ["services|الخدمات|خدمات", "/services", "Services", "الخدمات"],
    ["help center|مركز المساعدة", "/help", "Help Center", "مركز المساعدة"],
    ["cards|البطاقات|الكروت", "/services/cards", "Cards", "الكروت"],
    ["transfers|التحويلات", "/services/transfers", "Transfers", "التحويلات"],
    ["atm|atm & cash|الصراف", "/services/atm", "ATM & Cash", "الصراف"],
    ["payments|المدفوعات", "/services/payments", "Payments", "المدفوعات"],
    ["security|الامان|الأمان", "/services/security", "Security", "الأمان"],
    [
      "digital banking|الخدمات الرقمية",
      "/services/digital",
      "Digital Banking",
      "الخدمات الرقمية",
    ],
  ];
  for (const [words, path, en, arab] of routes) {
    if (
      new RegExp(
        "^(?:(?:show me|open|go to|take me to|where is|افتح|وديني|فين) (?:the )?)?(" +
          words +
          ")(?: page)?$",
      ).test(q)
    )
      return [
        ar ? "من هنا تقدر تفتح الصفحة" : "Here’s the page you asked for.",
        path,
        ar ? arab : en,
      ];
  }
}
form.onsubmit = async (e) => {
  e.preventDefault();
  const input = form.elements.text,
    text = input.value.trim(),
    ar = arabic(text);
  if (input.disabled) return;
  if (!text) return add("Please describe the problem. / اكتب المشكلة");
  input.value = "";
  if (privateText.test(text)) return add(warning);
  const reply = general(text, ar);
  if (reply) {
    add(text, null, null, true);
    add(...reply);
    return;
  }
  input.disabled =
    $("reset").disabled =
    form.querySelector("button").disabled =
      true;
  input.placeholder = ar ? "جاري التحليل…" : "Analyzing…";
  try {
    const data = await analyze(text, pending);
    add(text, null, null, true);
    context(data.clarify && !data.unsupported ? text : "");
    if (data.clarify) {
      const prompt = ar
        ? "ممكن توضح بكلمات بسيطة؟ مثلاً الكارت ضاع ولا مش شغال؟"
        : "What happened? For example, was a transfer pending or declined?";
      add(prompt, "/services", ar ? "اختار قسم" : "Browse services");
    } else {
      add(
        (ar ? "توقع النموذج · " : "Model prediction · ") +
          data.label +
          (data.translation ? "\nالترجمة المستخدمة · " + data.translation : ""),
        data.url,
        ar ? "شوف الخطوات" : "Your solution",
      );
    }
  } catch (err) {
    add(err.message);
  } finally {
    input.disabled =
      $("reset").disabled =
      form.querySelector("button").disabled =
        false;
    input.placeholder = "Ask Floos · اكتب سؤالك";
    if (!chat.hidden) input.focus();
  }
};
