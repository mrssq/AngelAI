# Windows Server 2025 deployment

> **Authorized lab systems only.** The Windows client demo has no server launcher. These instructions apply to separately built server media. Use an isolated network, a reviewed change plan, and tested recovery access. End-to-end server deployment remains unverified.

## Use

On an x64 Server 2025 desktop with a browser and the Microsoft Visual C++ x64 runtime, keep AngelAI Server.exe next to Server Files. Verify the distribution hash. Sign in to Windows and open the launcher. It uses normal Windows elevation, checks product type, computer name and build 26100 through WMI, then verifies a local copy against its embedded SHA-256 list. Expect a delay on slower disks. A linked target path or different existing file stops the installer. The build is unsigned. Do not alter Windows script policy.

On first use, a Windows administrator confirms the local computer. The application stores a fingerprint derived from MachineGuid and computer name under HKLM\SOFTWARE\AngelAI\Enrollment. This is a binding to a Windows installation, not a password. A different machine or renamed computer needs a new confirmation. Revocation consists of closing AngelAI and having a Windows administrator remove only this application's Enrollment value. The next launch requests authorization again. Use the installed executable under Program Files\AngelAI\Server-<first 12 hex digits of the AngelAI.exe SHA-256> on subsequent runs. Snapshots are optional. Use a tested recovery plan.

The PowerShell worker verifies the binding, OS and current administrator token for each operation. VMware is optional. Physical servers, static addresses and connected adapters are accepted by design. Approved tasks can modify Windows features, firewall profiles, domain policy and network services. Remote administration is outside this product. The UI uses a per-process session restricted to 127.0.0.1. Keep the controller open and protect the signed-in desktop.

## Company deployment

Choose Qwen Offline and Company setup. Qwen recognizes the brief and extracts department names. The planner checks the names and orders the requested services. Supply any missing domain, departments, headcount and DHCP range. Use a free range on the server's static private /24, excluding the server. Company approval authorizes this DHCP server in AD, sets local DNS and activates the scope. Confirm the network has no competing DHCP server. A standalone scope request stays inactive.

The generated proposal assumes an even split in department order. Accounts use the department and a three-digit number, remain disabled and belong to the department group. A directory role is distinct from promotion. New forests must use .test or .example. Server applications on other domains can read inventory. Directory changes are restricted to the supported namespace. This is a single-server, new-forest workflow. Existing conflicting resources stop execution.

Review the explicit operations. Before a promotion, verify a preferred static address, local DNS plan, recovery access and Windows prerequisites. Enter the DSRM secret only at the new Windows PowerShell console. The app calls the AD DS prerequisite check before installing a new forest with DNS. It requests a manual restart. Close the app after the checkpoint, restart through Windows, sign in, reopen the same installed executable and select Activity History, the prior plan and Check again and replan. Approve the new preview. Check AD domain, forest root, NTDS, DNS zone and the remaining resources. No unattended replay occurs.

The application creates read-only encrypted SMB shares on empty department folders with NTFS read permissions for their managed groups. The company plan links the 900-second screen lock GPO to the listed department OUs. Check actual lease issuance and client policy application separately. Set individual passwords and enable accounts through Windows when ready.

## Diagnostics and build

Use %LOCALAPPDATA%\AngelAI\server-preflight.txt and enrollment.jsonl for local setup and inventory outcomes. Inventory allows up to ten minutes for Windows Server Manager. The startup window shows elapsed time. A worker.timeout result records the last known phase from the worker, or before-script-marker if no progress record was available. No changes are authorized by a timeout. Preserve guest.sqlite for restart recovery. Never send passwords, API keys, the browser session or a live database. Review the local AD DS deployment events and dcpromo.log if Windows rejects promotion. Check the boot identifier and restart indicators before any retry.

After building the executable and UI as described in the README, run the following in the checkout.

~~~powershell
.\.venv\Scripts\python.exe -m tools.server_media ".local\v1\portable\AngelAI" ".local\v1\portable\AngelAI\Offline AI" ".local\server-media"
~~~

Review the exact Guest.ps1 bytes and update angel/worker_hash.py before packaging a changed worker. The builder checks the worker and model digests. The installer requires the x64 .NET Framework compiler at build time. See [Microsoft forest installation](https://learn.microsoft.com/en-us/powershell/module/addsdeployment/install-addsforest?view=windowsserver2025-ps), [forest prerequisites](https://learn.microsoft.com/en-us/powershell/module/addsdeployment/test-addsforestinstallation?view=windowsserver2025-ps), [SMB shares](https://learn.microsoft.com/en-us/powershell/module/smbshare/new-smbshare?view=windowsserver2025-ps) and [GPO registry settings](https://learn.microsoft.com/en-us/powershell/module/grouppolicy/set-gpregistryvalue?view=windowsserver2025-ps).
