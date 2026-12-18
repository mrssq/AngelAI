import {
  LayoutDashboard,
  Sparkles,
  Server,
  Network,
  Users,
  Globe2,
  ScrollText,
  Waypoints,
  ShieldCheck,
  Award,
  DatabaseBackup,
  History,
  ChartNoAxesCombined,
  Settings,
  Info,
} from "lucide-react";
export const nav = [
  ["dashboard", "Dashboard", "لوحة التحكم", LayoutDashboard],
  ["assistant", "AI Assistant", "المساعد الذكي", Sparkles],
  ["history", "Activity History", "سجل النشاط", History],
  ["reports", "Reports", "التقارير", ChartNoAxesCombined],
  ["server", "Server Management", "إدارة الخادم", Server],
  ["ad", "Active Directory", "الدليل النشط", Network],
  ["users", "Users & Groups", "المستخدمون والمجموعات", Users],
  ["dns", "DNS & DHCP", "DNS و DHCP", Globe2],
  ["gpo", "Group Policy", "نهج المجموعة", ScrollText],
  ["net", "Networking", "الشبكات", Waypoints],
  ["security", "Security", "الأمان", ShieldCheck],
  ["cert", "Certificates", "الشهادات", Award],
  ["backup", "Backup", "النسخ الاحتياطي", DatabaseBackup],
  ["settings", "Settings", "الإعدادات", Settings],
  ["about", "About", "حول التطبيق", Info],
] as const;

export const actions: Record<string, string[]> = {
  server: ["inventory","iis","iis_health", "files", "folder","folder_read", "permissions"],
  ad: ["directory", "forest", "ou"],
  users: ["user", "group"],
  dns: ["zone", "record", "scope", "dns", "dhcp"],
  gpo: ["policy"],
  net: ["network"],
  security: ["security", "firewall", "enable_firewall"],
  cert: ["certificates","lab_cert", "ca"],
  backup: ["backup_status", "backup"],
};
export const examples: Record<string, string[]> = {
  iis_health: ["Check IIS","Local service and HTTP response","Check IIS status","فحص IIS","الخدمة واستجابة HTTP","افحص IIS"],
  lab_cert: ["Create lab certificate","Self-signed, 30 days, no trust changes","Create lab certificate portal.test","شهادة مختبر","توقيع ذاتي لمدة 30 يوماً","أنشئ شهادة مختبر portal.test"],
  folder_read: ["Allow folder reading","Direct read rule for a managed Lab group","Give group LabFinance read access to folder Finance","السماح بالقراءة","قراءة لمجموعة مختبر محددة","امنح مجموعة LabFinance قراءة مجلد Finance"],
  inventory: [
    "Check server status",
    "Review roles and system details",
    "Show server inventory",
    "فحص حالة الخادم",
    "مراجعة الأدوار وتفاصيل النظام",
    "اعرض حالة الخادم",
  ],
  user: [
    "Create a user",
    "Set up a disabled AD account",
    "Create user Lina",
    "إنشاء مستخدم",
    "إعداد حساب معطل في الدليل",
    "أنشئ مستخدم باسم Lina",
  ],
  zone: [
    "Configure DNS",
    "Add a primary DNS zone",
    "Create DNS zone acme.test",
    "إعداد DNS",
    "إضافة منطقة DNS أساسية",
    "أنشئ منطقة DNS باسم acme.test",
  ],
  network: [
    "Check networking",
    "Inspect local adapters",
    "Check network adapters",
    "فحص الشبكة",
    "استعراض المحولات المحلية",
    "افحص الشبكة",
  ],
  security: [
    "Review security",
    "Check Defender protection",
    "Check security",
    "مراجعة الأمان",
    "حالة الحماية المحلية",
    "افحص الأمان",
  ],
  backup_status: [
    "Review backups",
    "Check the latest backup status",
    "Show backup status",
    "مراجعة النسخ",
    "فحص آخر نسخة احتياطية",
    "اعرض حالة النسخ الاحتياطي",
  ],
  certificates: [
    "Check certificates",
    "Review machine expiry counts",
    "Check certificates",
    "فحص الشهادات",
    "مواعيد انتهاء شهادات الجهاز",
    "افحص الشهادات",
  ],
  firewall: [
    "Inspect firewall",
    "Review all three profiles",
    "Show firewall profiles",
    "فحص جدار الحماية",
    "مراجعة ملفات التعريف الثلاثة",
    "افحص جدار الحماية",
  ],
  enable_firewall: [
    "Enable firewall",
    "Enable every firewall profile",
    "Enable firewall",
    "تفعيل جدار الحماية",
    "تفعيل جميع ملفات التعريف",
    "فعل جدار الحماية",
  ],
  permissions: [
    "Inspect permissions",
    "Review C:\\AngelLab ACL summary",
    "Check permissions",
    "فحص الأذونات",
    "ملخص أذونات مجلد المختبر",
    "افحص صلاحيات",
  ],
  folder: [
    "Create folder",
    "Under C:\\AngelLab",
    "Create folder Finance",
    "إنشاء مجلد",
    "داخل مجلد المختبر",
    "أنشئ مجلد Finance",
  ],
  forest: [
    "Create forest",
    "New domain controller with DNS",
    "Create forest acme.test",
    "إنشاء غابة",
    "وحدة تحكم مجال جديدة مع DNS",
    "أنشئ غابة acme.test",
  ],
  directory: [
    "Check domain",
    "Review the local domain level",
    "Check domain",
    "فحص المجال",
    "مراجعة المستوى الوظيفي",
    "افحص مجال",
  ],
  ou: [
    "Create OU",
    "At the domain root",
    "Create OU Finance",
    "إنشاء وحدة تنظيمية",
    "داخل جذر المجال",
    "أنشئ وحدة تنظيمية Finance",
  ],
  group: [
    "Create group",
    "Global security group",
    "Create group FinanceTeam",
    "إنشاء مجموعة",
    "مجموعة أمان عامة",
    "أنشئ مجموعة FinanceTeam",
  ],
  policy: [
    "Create a GPO",
    "Empty and unlinked",
    "Create GPO Workstations",
    "إنشاء نهج",
    "نهج فارغ غير مرتبط",
    "أنشئ نهج مجموعة Workstations",
  ],
  record: [
    "Add A record",
    "Map a name to a private IPv4 address",
    "Add A record web 10.1.2.3 acme.test",
    "إضافة سجل A",
    "ربط اسم بعنوان IPv4 خاص",
    "أضف سجل web 10.1.2.3 acme.test",
  ],
  scope: [
    "Create DHCP scope",
    "Inactive IPv4 range within a /24",
    "Create DHCP scope Office 10.1.2.10 10.1.2.99",
    "إنشاء نطاق DHCP",
    "نطاق غير نشط ضمن ‎/24",
    "أنشئ نطاق DHCP Office 10.1.2.10 10.1.2.99",
  ],
};
export const roles: Record<string, string> = {
  ad: "AD DS",
  gpmc: "GPMC",
  backup: "Windows Server Backup",
  iis: "IIS",
  ca: "AD CS",
  files: "File Server",
  dns: "DNS",
  dhcp: "DHCP",
};
for (const [id, name] of Object.entries(roles))
  examples[id] = [
    "Install " + name,
    "Role and management tools",
    "Install " + name,
    "تثبيت " + name,
    "الدور وأدوات الإدارة",
    "ثبت " + name,
  ];
export const labels: Record<string, string[]> = {
  company_provider:["Choose Qwen Offline or Local rules for a company deployment.","اختر النموذج المحلي أو القواعد المحلية لتجهيز الشركة."],
  dhcp_range:["DHCP start and end IPv4","بداية ونهاية نطاق DHCP"],
  departments:["Departments","الأقسام"],
  employees:["Employee count","عدد الموظفين"],
  promotion_failed:["Windows stopped forest setup. Review the server console and DirectoryServices deployment logs.","أوقف ويندوز تجهيز الغابة. راجع سجل التثبيت ووحدة تحكم الخادم."],
  model_disagreement:["The model and the local safety checks disagree. Rephrase or choose Local rules.","لم يتفق النموذج مع التحقق المحلي. أعد الصياغة أو اختر القواعد المحلية."],
  offline_missing:["Offline AI files are missing or failed the integrity check.","ملفات الذكاء المحلي مفقودة أو غير سليمة."],
  offline_failed:["Offline inference failed. Check free memory and retry.","تعذّر تشغيل النموذج المحلي. تحقق من الذاكرة المتاحة ثم أعد المحاولة."],
  preview: ["Awaiting approval", "بانتظار الموافقة"],
  blocked: ["Prerequisite missing", "متطلب مفقود"],
  simulated: ["Simulation complete", "اكتملت المحاكاة"],
  verified: ["Verified", "تم التحقق"],
  failed: ["Failed", "فشل التنفيذ"],
  running: ["Running", "قيد التنفيذ"],
  expired: ["Expired", "انتهت الصلاحية"],
  cancelled: ["Cancelled", "ألغيت"],
  interrupted: ["Interrupted", "انقطع التنفيذ"],
  restart_required: ["Restart required", "يلزم إعادة التشغيل"],
  checking: ["Checking state", "فحص الحالة"],
  applying: ["Applying", "جارٍ التطبيق"],
  skipped: ["Already present", "موجود مسبقاً"],
  simulated_step: ["Simulated", "محاكاة"],
  observed: ["Observed", "تمت المعاينة"],
  matched: ["State confirmed", "تأكدت الحالة"],
  denied: [
    "Open the private link shown in the launcher.",
    "افتح الرابط الخاص من نافذة التشغيل.",
  ],
  domain_required: [
    "Create a lab forest first or use the enrolled domain controller.",
    "أنشئ غابة مختبر أولاً أو استخدم وحدة تحكم المجال المسجلة.",
  ],
  role_required: [
    "Install the required role first.",
    "ثبت الدور المطلوب أولاً.",
  ],
  zone_required: [
    "Create the specified DNS zone first.",
    "أنشئ منطقة DNS المحددة أولاً.",
  ],
  restart: [
    "Restart Windows, sign in and reopen AngelAI. In Activity History choose Check again and replan.",
    "أعد تشغيل الجهاز الافتراضي ثم راجع الخطة.",
  ],
  ambiguous: [
    "Try one explicit task per clause. Use “Create OU Sales” or “Install IIS”.",
    "حدد مهمة واحدة في كل جملة مثل «أنشئ وحدة تنظيمية Sales».",
  ],
  unsupported: [
    "That task is outside the supported catalog.",
    "هذه المهمة خارج نطاق العمليات المدعومة.",
  ],
  invalid: [
    "Check the name, private IP range and .test or .example domain.",
    "تحقق من الاسم وعناوين الشبكة الخاصة ونطاق ‎.test أو ‎.example.",
  ],
  secret: [
    "Remove credentials and secrets before continuing.",
    "احذف بيانات الدخول والأسرار قبل المتابعة.",
  ],
  provider: [
    "Provider unavailable or invalid response. Check the model in Settings.",
    "تعذر الوصول إلى المزود أو تفسير الرد. راجع النموذج في الإعدادات.",
  ],
  conflict: [
    "A conflicting resource exists. Nothing will be overwritten.",
    "يوجد تعارض مع مورد سابق. لن يتم استبداله.",
  ],
  stale: [
    "Preview has expired or changed. Plan the task again.",
    "انتهت صلاحية الخطة أو تغيرت. أنشئ خطة جديدة.",
  ],
  busy: [
    "An operation is in progress. Wait and retry.",
    "هناك عملية قيد التنفيذ. حاول لاحقاً.",
  ],
  unverified: [
    "The resulting state could not be verified.",
    "تعذر التحقق من الحالة النهائية.",
  ],
  confirm: ["The confirmation did not match.", "نص التأكيد غير مطابق."],
  guest: [
    "Guest check failed. Review the VM console and event logs.",
    "تعذر فحص الخادم. راجع وحدة التحكم والسجلات.",
  ],
  prerequisite: [
    "Check the static IPv4 address, role tools and pending restarts.",
    "تحقق من عنوان IPv4 الثابت والأدوات وإعادة التشغيل المعلقة.",
  ],
  enrollment: [
    "Guest identity or authorization rejected.",
    "تم رفض هوية الجهاز أو صلاحياته.",
  ],
  unexpected: [
    "Unable to complete the request. Refresh Activity History before retrying.",
    "تعذر إكمال الطلب. راجع سجل النشاط قبل المحاولة مجدداً.",
  ],
};
export type Step = { kind: string; args: Record<string, string> };
export type Plan = {
  id: string;
  digest: string;
  created: number;
  target: string;
  actor: string;
  simulated: boolean;
  steps: Step[];
  status: string;
  high: boolean;
  error?: string;
  provider: string;
  before: Record<string, unknown>[];
  events: {
    time: number;
    status: string;
    step: number | null;
    evidence: Record<string, unknown> | null;
  }[];
};
export type State = {
  simulated: boolean;
  target: string;
  history: Plan[];
  facts: {
    roles: string[];
    domain: string | null;
    zones: string[];
    restart: boolean;
    build: string;
    staticIPv4?: string[];
    adaptersUp?: number;
  };
  providers: Record<string, { model: string; configured: boolean }>;
};

const fragment = typeof location === "undefined" ? "" : location.hash.slice(1);
if (fragment) {
  sessionStorage.setItem("angel", fragment);
  history.replaceState(null, "", location.pathname);
}
export async function api(path: string, body?: unknown) {
  const res = await fetch("/api/" + path, {
    method: body ? "POST" : "GET",
    headers: {
      Authorization: "Bearer " + sessionStorage.getItem("angel"),
      "Content-Type": "application/json",
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) throw Error((await res.json()).code);
  return path.endsWith("/events") ? res : res.json();
}
export async function watch(id: string, update: (p: Plan) => void) {
  const stream = ((await api("plans/" + id + "/events")) as Response)
    .body!.pipeThrough(new TextDecoderStream())
    .getReader();
  let buffer = "";
  while (true) {
    const { done, value } = await stream.read();
    if (done) break;
    buffer += value;
    const items = buffer.split("\n\n");
    buffer = items.pop()!;
    for (const item of items)
      if (item.startsWith("data: ")) update(JSON.parse(item.slice(6)));
  }
}
