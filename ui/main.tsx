import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  PanelLeft,
  ChevronRight,
  ChevronDown,
  Server,
  Moon,
  Sun,
  ArrowUp,
  ArrowUpRight,
  Plus,
  ShieldCheck,
  X,
  Languages,
  FlaskConical,
  RotateCw,
  Cpu,
  Check,
  LoaderCircle,
  LockKeyhole,
  Download,
  History,
  UserPlus,
  Globe2,
  Network,
  Shield,
  DatabaseBackup,
  ClipboardList,
  TriangleAlert,
  GraduationCap,
  RefreshCw,
} from "lucide-react";
import {
  actions,
  api,
  examples,
  labels,
  nav,
  roles,
  watch,
  type Plan,
  type State,
  type Step,
} from "./data";
import { Wings } from "./Wings";
import "./style.css";

const providers: Record<string, string> = {
  offline: "Qwen 2.5 · Offline",
  local: "Local planner",
  openai: "OpenAI",
  gemini: "Gemini",
  ollama: "Ollama",
};
const suggestions = [
  ["inventory", "user", "zone"],
  ["network", "security", "backup_status"],
  ["forest", "group", "iis"],
];
const icons = [
  Server,
  UserPlus,
  Globe2,
  Network,
  Shield,
  DatabaseBackup,
  Network,
  UserPlus,
  Server,
];
const newId = () => crypto.randomUUID();
function App() {
  const [ar, setAr] = useState(localStorage.lang === "ar"),
    [light, setLight] = useState(localStorage.theme === "light");
  const [page, setPage] = useState("assistant"),
    [sidebar, toggle] = useState(innerWidth > 960);
  const [data, setData] = useState<State>(),
    [err, error] = useState(""),
    [text, setText] = useState(""),
    [busy, wait] = useState(false);
  const [provider, choose] = useState<string>(localStorage.provider || "local"),
    [showPicker, pick] = useState(false);
  const [dialog, setDialog] = useState(newId),
    [plan, setPlan] = useState<Plan>(),
    [question, ask] = useState<string[]>(),
    [confirm, type] = useState("");
  const [batch, shuffle] = useState(0),
    [filter, search] = useState("");
  const input = useRef<HTMLTextAreaElement>(null),
    main = useRef<HTMLElement>(null);
  const t = (en: string, arabic: string) => (ar ? arabic : en);
  const label = (s: string) => (labels[s] || labels.unexpected)[+ar];
  const ex = (s: string, i = 0) => examples[s]?.[i + (ar ? 3 : 0)] || s;
  const companyLabels: Record<string, string[]> = {
    roster: [t("Stage employee accounts", "تجهيز حسابات الموظفين"),t("Disabled accounts numbered by department with group membership", "حسابات معطلة مرقمة حسب القسم مع عضوية المجموعة")],
    share: [t("Create encrypted SMB share","إنشاء مشاركة SMB مشفرة"),t("Read access for the department group only. Empty folders only.","قراءة لمجموعة القسم فقط. المجلدات الفارغة فقط.")],
    baseline: [t("Configure screen lock policy","تجهيز سياسة قفل الشاشة"),t("15-minute timeout and password on resume. Linked only to the listed department OUs.","قفل بعد 15 دقيقة وكلمة مرور عند العودة. يتم ربطها بالأقسام المحددة فقط.")],
  };
  const title = (s: Step) => companyLabels[s.kind]?.[0] || ex(s.kind === "role" ? s.args.role : s.kind);
  const [outline, setOutline] = useState<{domain?:string, departments?:string[], employees?:number}>();
  const name = (id: string) => nav.find((n) => n[0] === id)![ar ? 2 : 1];
  const providerName = (id: string) =>
    id === "local" ? t("Local rules", "قواعد محلية") : id==="offline"? t("Qwen 2.5 · Offline","Qwen 2.5 · محلي"):providers[id];
  const sim = data?.simulated,
    fresh = !plan && !question;
  const required = plan?.simulated ? "SIMULATE" : plan?.target;
  const mode = sim ? t("Simulation", "محاكاة") : t("Live server", "خادم فعلي");
  const refresh = async () => {
    const state = await api("state");
    if(!localStorage.provider) choose(state.defaultProvider);
    setData(state);
    return state;
  };
  const attempt = async (fn: () => Promise<void>) => {
    error("");
    wait(true);
    try {
      await fn();
    } catch (e) {
      error((e as Error).message);
    } finally {
      wait(false);
    }
  };
  useEffect(() => {
    const media = matchMedia("(max-width:960px)");
    const change = () => toggle(!media.matches);
    media.addEventListener("change", change);
    return () => media.removeEventListener("change", change);
  }, []);
  useEffect(() => {
    void attempt(async () => {
      await refresh();
    });
  }, []);
  useEffect(() => {
    document.documentElement.dir = ar ? "rtl" : "ltr";
    document.documentElement.lang = ar ? "ar" : "en";
    document.documentElement.className = light ? "light" : "";
    localStorage.lang = ar ? "ar" : "en";
    localStorage.theme = light ? "light" : "dark";
  }, [light, ar]);
  useEffect(() => {
    main.current?.scrollTo(0, 0);
  }, [page, plan?.id]);
  useEffect(() => {
    if (plan?.status === "running") {
      let active = true;
      watch(plan.id, (p) => {
        if (active) setPlan(p);
      })
        .then(() => refresh())
        .catch(() => error("unexpected"));
      return () => {
        active = false;
      };
    }
  }, [plan?.id, plan?.status]);
  function go(id: string) {
    setPage(id);
    pick(false);
    error("");
    search("");
    if (innerWidth <= 960) toggle(false);
  }
  function reset() {
    go("assistant");
    setDialog(newId());
    setPlan(undefined);
    ask(undefined);
    setOutline(undefined);
    setText("");
    type("");
  }
  function draft(k: string) {
    reset();
    setText(ex(k, 2));
    setTimeout(() => input.current?.focus(), 30);
  }
  function select(s: string) {
    localStorage.provider = s;
    choose(s);
    pick(false);
  }
  function submit() {
    if (!text.trim() || busy) return;
    void attempt(async () => {
      const p = await api("plans", {
        text,
        provider,
        conversation: dialog,
        language: ar ? "ar" : "en",
      });
      type("");
      setText("");
      ask(p.missing);
      setOutline(p.outline);
      setPlan(p.missing ? undefined : p);
      pick(false);
      if (!p.missing) await refresh();
    });
  }
  function operate(which: string) {
    if (!plan) return;
    void attempt(async () => {
      const p = await api(
        "plans/" + plan.id + "/" + which,
        which === "approve"
          ? { approve: true, digest: plan.digest, confirmation: confirm }
          : {},
      );
      setPlan(p);
      type("");
      if (p.status !== "running") await refresh();
    });
  }
  function download(p: Plan) {
    const blob = URL.createObjectURL(
      new Blob([JSON.stringify(p, null, 2)], { type: "application/json" }),
    );
    const a = document.createElement("a");
    a.href = blob;
    a.download =
      "AngelAI-" + (p.simulated ? "SIMULATION-" : "guest-") + p.id + ".json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(blob), 1000);
  }
  function open(p: Plan) {
    reset();
    setPlan(p);
  }
  const switchLang = (
    <button
      className="icon"
      aria-label={t("العربية", "English")}
      title={t("العربية", "English")}
      onClick={() => setAr(!ar)}
    >
      <Languages />
    </button>
  );
  const theme = (
    <button
      className="icon"
      aria-label={t("Change theme", "تغيير المظهر")}
      title={t("Change theme", "تغيير المظهر")}
      onClick={() => setLight(!light)}
    >
      {light ? <Moon /> : <Sun />}
    </button>
  );
  const alert = err && (
    <div role="alert" className="alert">
      <TriangleAlert />
      {label(err)}
      <button className="icon" onClick={() => error("")}>
        <X />
      </button>
    </div>
  );
  if (!data)
    return (
      <div className="startup">
        <img src="/wing.svg" width="60" />
        <h2>AngelAI · 1.0.0</h2>
        {alert || <LoaderCircle className="spin" />}
        <button onClick={() => location.reload()}>
          {t("Reload", "إعادة التحميل")}
        </button>
      </div>
    );
  const history = (reports = false, limit = 100) => {
    const list = data.history
      .filter(
        (p) =>
          (!reports ||
            !["preview", "running", "expired", "cancelled"].includes(
              p.status,
            )) &&
          (p.steps.map(title).join(" ") + p.status + JSON.stringify(p.steps))
            .toLowerCase()
            .includes(filter.toLowerCase()),
      )
      .slice(0, limit);
    return (
      <div className="list">
        {list.map((p) => (
          <div key={p.id} className="row">
            <button onClick={() => open(p)}>
              <span>
                <strong>
                  {title(p.steps[0])}
                  {p.steps.length > 1 ? " +" + (p.steps.length - 1) : ""}
                </strong>
                <small>
                  {new Date(p.created * 1000).toLocaleString(ar ? "ar" : "en")}{" "}
                  · {p.target}
                </small>
              </span>
              <span className={"pill " + p.status}>{label(p.status)}</span>
            </button>
            {reports ? (
              <button
                className="icon"
                aria-label="JSON"
                onClick={() => download(p)}
              >
                <Download />
              </button>
            ) : (
              <ChevronRight />
            )}
          </div>
        ))}
        {!list.length && (
          <div className="empty">
            <History />
            {t("No matching activity yet.", "لا توجد أنشطة مطابقة بعد.")}
          </div>
        )}
      </div>
    );
  };
  const composer = (
    <div className="composer">
      <textarea
        dir="auto"
        maxLength={1500}
        ref={input}
        value={text}
        disabled={busy}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
            e.preventDefault();
            submit();
          }
        }}
        placeholder={
          question
            ? t("Enter the missing details…", "أدخل التفاصيل الناقصة…")
            : t(
                "Ask AngelAI to manage your server…",
                "اطلب من AngelAI إدارة الخادم…",
              )
        }
      />
      <div className="tools">
        <button
          className="picker"
          onClick={() => pick(!showPicker)}
          aria-expanded={showPicker}
        >
          <Cpu />
          {providerName(provider)}
          <ChevronDown size={14} />
        </button>
        {showPicker && (
          <div className="popup">
            {Object.keys(providers).map((id) => (
              <button key={id} onClick={() => select(id)}>
                {providerName(id)}
                {provider === id && <Check />}
              </button>
            ))}
          </div>
        )}
        <button
          className="send"
          disabled={!text.trim() || busy}
          aria-label={t("Send request", "إرسال الطلب")}
          onClick={submit}
        >
          {busy ? <LoaderCircle className="spin" /> : <ArrowUp />}
        </button>
      </div>
    </div>
  );
  const approvalNote = (
    <div className="note">
      <LockKeyhole />
      {t(
        "All changes require your approval before execution.",
        "تتطلب جميع التغييرات موافقتك قبل التنفيذ.",
      )}
    </div>
  );
  const assistant = (
    <div className={"assistant " + (fresh ? "fresh" : "")}>
      {fresh ? (
        <>
          <Wings />
          <h1>
            {t("How can I help you ", "كيف يمكنني مساعدتك ")}
            <em>{t("today?", "اليوم؟")}</em>
          </h1>
          <p className="sub">
            {t(
              "Manage your Windows Server in English or Arabic.",
              "أدر خادم ويندوز باللغة العربية أو الإنجليزية.",
            )}
          </p>
        </>
      ) : (
        <div className="between">
          <h2>
            {question
              ? t("A few more details", "تفاصيل إضافية")
              : t("Deployment plan", "خطة التنفيذ")}
          </h2>
          <button className="minor" onClick={reset}>
            <Plus />
            {t("New chat", "محادثة جديدة")}
          </button>
        </div>
      )}
      {question && (
        <div className="panel">
          <h3>
            {t("Please provide", "يرجى إدخال")} <bdi>{question.map(k=>labels[k]?label(k):k).join(", ")}</bdi>
          </h3>
          {outline && <p dir="auto">{outline.domain} · {outline.departments?.join(" / ")} · {outline.employees} {t("employees","موظف")}</p>}
          <p>{question.includes("dhcp_range") ? t("Enter the first and last free address on the server’s /24. Approval activates DHCP. Confirm no other DHCP server serves this network.","أدخل أول وآخر عنوان متاح ضمن شبكة الخادم ‎/24. الموافقة تفعّل DHCP. تأكد من عدم وجود خادم DHCP آخر على الشبكة.") : question.includes("departments") ? t("List department names in Latin characters separated by commas.","أدخل أسماء الأقسام بالأحرف اللاتينية مفصولة بفواصل.") : question.includes("employees") ? t("Enter the total employee count. Accounts will be divided evenly.","أدخل إجمالي عدد الموظفين لتوزيع الحسابات بالتساوي.") : t(
              "Use a short Latin name, a .test domain or a private IPv4 address as requested.",
              "استخدم اسماً لاتينياً قصيراً أو مجال ‎.test أو عنوان IPv4 خاصاً حسب المطلوب.",
            )}
          </p>
        </div>
      )}
      {plan && (
        <section className="panel plan">
          <div className="between">
            <span className={"pill " + plan.status}>{label(plan.status)}</span>
            <button
              className="icon"
              aria-label="Download JSON"
              onClick={() => download(plan)}
            >
              <Download />
            </button>
          </div>
          <p>
            {mode} · {plan.target} · {providerName(plan.provider)} ·{" "}
            {new Date(plan.created * 1000).toLocaleTimeString()}
          </p>
          {plan.steps.some(s=>s.kind==="roster") && <p>{t("Review the distribution and disabled accounts. Shares are read-only. After a restart, open Activity History and replan.","راجع التوزيع والحسابات المعطلة والمشاركات للقراءة فقط. بعد إعادة التشغيل افتح سجل النشاط وأعد التخطيط.")}</p>}
          {plan.steps.map((s, i) => {
            const event = plan.events.filter((e) => e.step === i).at(-1),
              b = plan.before[i];
            const status = event
              ? label(event.status)
              : b.present
                ? t("Already present", "موجود مسبقاً")
                : b.deferred
                  ? t("Check after prerequisites", "بعد المتطلبات")
                  : t("Planned", "مخطط");
            return (
              <div key={i} className="step">
                <div className="index">{i + 1}</div>
                <div>
                  <div className="between">
                    <strong>{title(s)}</strong>
                    <small>{status}</small>
                  </div>
                  <p>{s.kind==="scope" && s.args.domain
                    ? t("Authorize this server in AD and activate DHCP with local DNS. Confirm the range is free and no other DHCP server serves this /24.","اعتماد هذا الخادم في الدليل وتفعيل DHCP مع DNS المحلي. تأكد من خلو النطاق وعدم وجود خادم DHCP آخر.")
                    : companyLabels[s.kind]?.[1] || ex(s.kind === "role" ? s.args.role : s.kind, 1)}</p>
                  {s.kind==="roster" && <code dir="ltr">{s.args.parent}-001 … {s.args.parent}-{s.args.count.padStart(3,"0")}</code>}
                  {s.kind !== "role" &&
                    Object.entries(s.args).map(([k, v]) => (
                      <code key={k} dir="ltr">
                        {k} = {v}
                      </code>
                    ))}
                  {s.kind === "forest" && !sim && (
                    <p>
                      {t(
                        "Enter the recovery password in the guest console. A manual restart is required.",
                        "أدخل كلمة مرور الاسترداد في وحدة تحكم الخادم ثم أعد التشغيل يدوياً.",
                      )}
                    </p>
                  )}
                  <details>
                    <summary>{t("State & evidence", "الحالة والأدلة")}</summary>
                    <pre dir="ltr">
                      {JSON.stringify(
                        { before: b, after: event?.evidence || null },
                        null,
                        2,
                      )}
                    </pre>
                  </details>
                </div>
              </div>
            );
          })}
          {plan.error && (
            <div className="alert">
              <TriangleAlert />
              {label(plan.error)}
            </div>
          )}
          {plan.status === "restart_required" && <p>{label("restart")}</p>}
          {plan.simulated && (
            <p className="simNote">
              <FlaskConical />
              {t(
                "Simulation only. No real server changes.",
                "محاكاة فقط. لن يتغير الخادم الفعلي.",
              )}
            </p>
          )}
          {[
            "expired",
            "restart_required",
            "interrupted",
            "failed",
            "blocked",
          ].includes(plan.status) && (
            <button
              className="minor"
              disabled={busy}
              onClick={() => operate("replan")}
            >
              <RefreshCw />
              {t("Check again and replan", "تحقق من جديد وأعد التخطيط")}
            </button>
          )}
          {plan.status === "preview" && (
            <>
              {plan.high && (
                <label>
                  {t(
                    "Confirm this high-impact plan by typing ",
                    "لتأكيد هذه الخطة عالية التأثير اكتب ",
                  )}
                  <bdi>{required}</bdi>
                  <input
                    autoComplete="off"
                    dir="ltr"
                    value={confirm}
                    onChange={(e) => type(e.target.value)}
                    placeholder={required}
                  />
                </label>
              )}
              <div className="buttons">
                <button
                  className="minor"
                  onClick={() => operate("cancel")}
                  disabled={busy}
                >
                  {t("Cancel", "إلغاء")}
                </button>
                <button
                  className="primary"
                  disabled={busy || (plan.high && confirm !== required)}
                  onClick={() => operate("approve")}
                >
                  <ShieldCheck />
                  {sim
                    ? t("Approve simulation", "الموافقة على المحاكاة")
                    : t("Approve and run", "موافقة وتنفيذ")}
                </button>
              </div>
            </>
          )}
          <details>
            <summary>{t("Activity log", "سجل النشاط")}</summary>
            {plan.events.map((e, i) => (
              <p key={i}>
                {new Date(e.time * 1000).toLocaleTimeString()} ·{" "}
                {label(e.status)} {e.step !== null && title(plan.steps[e.step])}
              </p>
            ))}
          </details>
        </section>
      )}
      {alert}
      {!["preview", "running"].includes(plan?.status || "") && composer}
      {fresh && (
        <div className="suggestions">
          <div className="between">
            <span>{t("Quick starts", "مهام سريعة")}</span>
            <button disabled={busy} onClick={()=>{setText(t("Configure a Windows Server 2025 infrastructure for a company with 30 employees divided into IT, HR, and Accounting departments. Create an Active Directory domain named acme.test, organize the departments, configure DNS and DHCP, create employee accounts and groups, configure appropriate Group Policies, and prepare department file shares.","جهز بنية تحتية لشركة فيها 30 موظف موزعين على أقسام تقنية المعلومات والموارد البشرية والمحاسبة. أنشئ مجال acme.test مع DNS وDHCP ومجموعات وحسابات وسياسات مجموعة ومشاركة ملفات للأقسام."));input.current?.focus()}}><UserPlus/>{t("Company setup","تجهيز شركة")}</button>
            <button
              onClick={() => shuffle((batch + 1) % 3)}
              title={t("More suggestions", "اقتراحات أخرى")}
            >
              <RotateCw />
              {t("Refresh", "تحديث")}
            </button>
          </div>
          <div className="cards">
            {suggestions[batch].map((k, i) => {
              const Icon = icons[i + batch * 3];
              return (
                <button
                  key={k}
                  onClick={() => draft(k)}
                  className={"card c" + i}
                >
                  <div className="between">
                    <i>
                      <Icon />
                    </i>
                    <ArrowUpRight />
                  </div>
                  <strong>{ex(k)}</strong>
                  <small>{ex(k, 1)}</small>
                </button>
              );
            })}
          </div>
        </div>
      )}
      {busy && <div className="note" role="status"><LoaderCircle className="spin"/>{provider==="offline"?t("Running Qwen on this computer…","يعالج نموذج Qwen طلبك محلياً…"):t("Checking your request…","جارٍ التحقق من طلبك…")}</div>}
      {approvalNote}
    </div>
  );
  const facts = (
    <div className="panel">
      <div className="between">
        <h3>{data.target}</h3>
        <span className="pill">{mode}</span>
      </div>
      {[
        [t("Server build", "إصدار الخادم"), sim ? mode : data.facts.build],
        [t("Domain", "المجال"), data.facts.domain],
        [t("Static IPv4","عنوان IPv4 الثابت"), data.facts.staticIPv4?.join(", ")],
        [t("Active adapters","المحولات النشطة"), data.facts.adaptersUp?.toString()],
        [
          t("Catalog roles", "الأدوار المدعومة"),
          data.facts.roles.map((k) => roles[k]).join(", "),
        ],
        [t("Lab zones", "مناطق المختبر"), data.facts.zones.join(", ")],
        [
          t("Restart pending", "إعادة تشغيل معلقة"),
          data.facts.restart ? t("Yes", "نعم") : t("No", "لا"),
        ],
      ].map(([k, v]) => (
        <div className="fact" key={k}>
          <span>{k}</span>
          <bdi>{v || "—"}</bdi>
        </div>
      ))}
    </div>
  );
  const other = (
    <div className="workspace">
      <div className="between">
        <h1>{name(page)}</h1>
        <button
          className="minor"
          onClick={() =>
            void attempt(async () => {
              await refresh();
            })
          }
        >
          <RefreshCw className={busy ? "spin" : ""} />
          {t("Refresh", "تحديث")}
        </button>
      </div>
      {alert}
      {["dashboard", "server"].includes(page) && facts}
      {page === "dashboard" && (
        <>
          <div className="between">
            <h3>{t("Recent activity", "آخر الأنشطة")}</h3>
            <button className="minor" onClick={reset}>
              <Plus />
              {t("New chat", "محادثة جديدة")}
            </button>
          </div>
          {history(false, 5)}
        </>
      )}
      {actions[page] && (
        <>
          <h3>
            {t(
              "Select a task to customize in the assistant",
              "اختر مهمة لتخصيصها في المساعد",
            )}
          </h3>
          <div className="tasks">
            {actions[page].map((k) => (
              <button className="card" key={k} onClick={() => draft(k)}>
                <div className="between">
                  <ClipboardList />
                  <ArrowUpRight />
                </div>
                <strong>{ex(k)}</strong>
                <small>{ex(k, 1)}</small>
              </button>
            ))}
          </div>
          {approvalNote}
        </>
      )}
      {["history", "reports"].includes(page) && (
        <>
          <input
            placeholder={t(
              "Filter by task or parameter…",
              "البحث بالمهمة أو المعامل…",
            )}
            value={filter}
            onChange={(e) => search(e.target.value)}
          />
          {history(page === "reports")}
        </>
      )}
      {page === "settings" && (
        <>
          <div className="panel">
            <h3>{t("Preferences", "التفضيلات")}</h3>
            <div className="fact">
              {t("Language", "اللغة")}
              {switchLang}
            </div>
            <div className="fact">
              {t("Appearance", "المظهر")}
              {theme}
            </div>
          </div>
          <div className="panel">
            <h3>{t("Planning provider", "مزود التخطيط")}</h3>
            {Object.keys(providers).map((id) => (
              <button className="option" key={id} onClick={() => select(id)}>
                <div>
                  <strong>{providerName(id)}</strong>
                  <small>
                    {id === "local"
                      ? t("Offline rules · No API key", "قواعد محلية دون مفتاح")
                      : data.providers[id].model +
                        " · " +
                        (id === "offline" ? (data.providers[id].configured?t("Bundled · CPU","مدمج · المعالج"):t("Missing files","ملفات مفقودة")):id === "ollama"
                          ? t("Local service required", "يتطلب خدمة محلية")
                          : data.providers[id].configured
                            ? t("Key configured", "مفتاح متاح")
                            : t("Key missing", "المفتاح غير متاح"))}
                  </small>
                </div>
                {provider === id && <Check />}
              </button>
            ))}
            <p>
              {t(
                "Qwen runs on this computer. Optional cloud providers receive only approved task words. Configure their keys outside the app.",
                "يعمل Qwen على هذا الجهاز. يتلقى المزود السحابي مصطلحات المهمة المعتمدة فقط. اضبط المفاتيح خارج التطبيق.",
              )}
            </p>
          </div>
          {facts}
          <p>
            {t(
              "Guest execution requires a separate launch inside the authorized virtual machine.",
              "يتطلب التنفيذ تشغيل التطبيق داخل الجهاز الافتراضي المصرح به.",
            )}
          </p>
        </>
      )}
      {page === "about" && (
        <>
          <div className="panel about">
            <img src="/wing.svg" width="72" />
            <h2>AngelAI · 1.0.0</h2>
            <p>
              {t(
                "Intelligent Windows Server Administration",
                "الإدارة الذكية لخوادم ويندوز",
              )}
            </p>
            <strong>
              {t("Your Intelligent Network Administrator", "مسؤول شبكتك الذكي")}
            </strong>
          </div>
          <div className="panel">
            <GraduationCap />
            <h3>
              {t(
                "Hebron University · Faculty of Information Technology",
                "جامعة الخليل · كلية تكنولوجيا المعلومات",
              )}
            </h3>
            <p>Network Administration &amp; LAB</p>
            <p>
              {t(
                "Supervised by Eng. Ibrahim Al-Sharif",
                "بإشراف المهندس إبراهيم الشريف",
              )}
            </p>
            <h4>{t("Project creator and lead developer", "منشئ المشروع والمطوّر الرئيسي")}</h4>
            <div className="fact" dir="ltr">Wadee Firas Al-Arja · وديع فراس العرجا</div>
            <h4>{t("Academic team members", "أعضاء الفريق الأكاديمي")}</h4>
            <div className="fact" dir="ltr">Saber Thawabteh · صابر ثوابته</div>
            <div className="fact" dir="ltr">Jawad Fawara · جواد فوارعة</div>
          </div>
        </>
      )}
    </div>
  );
  const menu = (a: number, b: number) =>
    nav.slice(a, b).map(([id, en, arabic, Icon]) => (
      <button
        key={id}
        className={page === id ? "active" : ""}
        onClick={() => go(id)}
      >
        <Icon />
        {t(en, arabic)}
      </button>
    ));
  return (
    <div className={"app " + (sidebar ? "expanded" : "")}>
      {sidebar && (
        <>
          <div className="scrim" onClick={() => toggle(false)} />
          <aside>
            <div className="brand">
              <img src="/wing.svg" />
              <bdi>
                Angel<span>AI</span>
              </bdi>
              <button
                className="icon close"
                aria-label={t("Close menu", "إغلاق القائمة")}
                onClick={() => toggle(false)}
              >
                <X />
              </button>
            </div>
            <nav>
              <h4>{t("Workspace", "مساحة العمل")}</h4>
              {menu(0, 4)}
              <h4>{t("Administration", "إدارة الخادم")}</h4>
              {menu(4, 13)}
            </nav>
            <footer>{menu(13, 15)}</footer>
          </aside>
        </>
      )}
      <section className="shell">
        <header>
          <button
            className="icon"
            aria-label="Menu"
            onClick={() => toggle(!sidebar)}
          >
            <PanelLeft />
          </button>
          <div className="rule" />
          <strong>{name(page)}</strong>
          <div className="spacer" />
          <button className="target" onClick={() => go("server")}>
            <Server />
            <bdi>{data.target}</bdi>
            <ChevronDown />
          </button>
          <span className={"mode " + (!sim ? "real" : "")}>
            <FlaskConical />
            {mode}
          </span>
          <div className="rule" />
          {switchLang}
          {theme}
        </header>
        <main
          ref={main}
          onClick={(e) => {
            if (!(e.target as HTMLElement).closest(".tools")) pick(false);
          }}
        >
          {page === "assistant" ? assistant : other}
        </main>
      </section>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
