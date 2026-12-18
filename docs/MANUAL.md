# User manual

Choose **Company setup** to fill the assistant with an editable example in either language. The server guide describes the prepared accounts, permissions and recovery steps. Verify the company name, departments, static subnet, suggested distribution and all operations before confirming. For an incomplete operation inspect the Activity log and each State & evidence panel before replanning. No command line is needed.

اختر **تجهيز شركة** لإدخال مثال قابل للتعديل. راجع اسم المجال والأقسام وعدد الموظفين ونطاق العناوين. الحسابات الجديدة معطلة والمجلدات للقراءة فقط. بعد إعادة التشغيل راجع سجل النشاط وأعد فحص الخطة قبل الموافقة مجدداً.


1. Start in simulation using [the source quick start](../README.md). For an authorized lab on the dedicated server follow [the server guide](SERVER.md) and open AngelAI Server.exe. For the installed copy use the versioned Program Files folder. Check the target and mode. Keep the control window open. Exit from that window after work completes. Simulation operates only on local SQLite data. Live server is available only through the authorized guest installation.
2. Select a language with the language button. Use the sun or moon for appearance. The layout mirrors for Arabic. Technical identifiers and raw JSON stay left-to-right.
3. Choose a planner in Settings or at the bottom of the composer. Qwen 2.5 uses the packaged weights on your CPU. First use hashes the full model and may take minutes on slow disks. Local rules uses a separate parser without Qwen. Other providers require the configuration in [config.example.md](../config.example.md). An unavailable provider returns an error. Select Qwen for offline inference.
4. Describe one to eight tasks. Separate them with commas, “and”, “then”, “ثم” or new lines. Shift+Enter inserts a line. A Quick start or an administration card inserts an editable example. No card executes immediately.
5. Answer a missing-field prompt with the requested name, domain or address. A follow-up A record can reuse the latest domain from this conversation. Select New chat to discard context. Ambiguous or out-of-catalog requests require rephrasing.
6. Review each step and expand State & evidence. Deferred checks run after earlier requirements are satisfied. Missing prerequisites block the whole plan. Check for unintended actions, omitted details and wrong parameters. Cancel a preview to discard it. Approval expires after 15 minutes.
7. Approve only the reviewed plan. Type SIMULATE for high-impact simulation or the displayed computer name for live writes. Watch the event log. An existing matching resource is skipped. Inspect evidence after completion. A restart or failure stops the remaining work.
8. Use Activity History to reopen a plan. Reports downloads a JSON record including mode, actor, parameters, timestamps and evidence. Keep these files private. Dashboard shows current catalog roles, domain, zones and actual activity. See [recovery](SERVER.md) before trying a failed guest plan again.

## Additional actions

Try `Check IIS status` after installing IIS, `Create lab certificate lessons.test` for a 30-day self-signed test certificate, or `Give group LabTeam read access to folder Handouts` in an enrolled test domain. Confirm every inserted dependency. A read rule does not prove effective access. A folder rule alone does not publish a share. Company setup can publish encrypted SMB shares.

## Example requests

These names and private ranges are fictional simulation fixtures. Company setup, unlike an individual scope request, can activate DHCP and link policy in live mode.

| English | العربية | Scope |
|---|---|---|
| Show server inventory | اعرض حالة الخادم | Managed roles and basic state |
| Install IIS and DNS | ثبت IIS ثم ثبت DNS | Install with management tools |
| Create forest atlas.test | أنشئ غابة atlas.test | New isolated forest, guest recovery prompt and restart |
| Create OU Finance | أنشئ وحدة تنظيمية Finance | Root OU |
| Create user Lina in OU Finance | أنشئ مستخدم Lina في وحدة تنظيمية Finance | Disabled account, creates missing OU |
| Create group Payroll | أنشئ مجموعة Payroll | Global security group |
| Create DNS zone lab.test | أنشئ منطقة DNS باسم lab.test | Primary lab zone |
| Add A record portal 10.20.0.8 lab.test | أضف سجل portal 10.20.0.8 lab.test | Private address only |
| Create DHCP scope Team 10.20.0.20 10.20.0.60 | أنشئ نطاق DHCP Team 10.20.0.20 10.20.0.60 | Inactive /24 |
| Create GPO Devices | أنشئ نهج مجموعة Devices | Empty, unlinked |
| Create folder Accounts | أنشئ مجلد Accounts | Under the lab root |
| Check permissions | افحص صلاحيات | Lab root ACL summary |
| Check network adapters | افحص الشبكة | Adapter counts |
| Check security | افحص الأمان | Defender status |
| Enable firewall | فعل جدار الحماية | Enables all profiles |
| Check certificates | افحص الشهادات | Machine certificate counts |
| Show backup status | اعرض حالة النسخ الاحتياطي | Installation and last status |

Resource names use 1–20 Latin letters, digits, underscores or hyphens, starting with a letter. DNS host labels disallow underscores and trailing hyphens. Domains use one short label and .test or .example. Values are normalized to lowercase. Scope endpoints must be private addresses in the same /24 in increasing order. Do not send passwords, model keys, private keys or real employee data.
