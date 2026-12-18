# Component review • 13 December 2026

All ten GitHub repositories were accessible. The GitHub API reported MIT for each. Dates below are repository push dates, which can include non-release activity. Reviewed upstream descriptions, README files and community module source manifests. The status indicates maintenance signals only. This is a dependency and privilege review, with no assurance of security certification or guest compatibility.

| Source | Last push | Dependencies and maintenance | 2025 assessment and decision |
|---|---|---|---|
| [PowerShell DSC](https://github.com/PowerShell/DSC) | Dec 13 | Open, DSC v3 binary and resource adapters | Candidate. Windows PowerShell resources need an adapter. Adopt the desired-state pattern only. Resource discovery and elevated execution need isolation. |
| [AI Shell](https://github.com/PowerShell/AIShell) | Jan 30 | Archived, interactive PowerShell 7 host, build requires 7.4+ | Excluded. An interactive shell and plugins exceed the catalog. No 2025 validation. |
| [AutomatedLab](https://github.com/AutomatedLab/AutomatedLab) | Nov 23 | Open, WMF 5+ or PS7, Hyper-V or Azure | Host provisioning conflicts with the existing VMware boundary. No validation on this 2025 VM. |
| [Enterprise Windows Lab](https://github.com/saeed-s-almalki/enterprise-windows-lab) | Sep 13 | Open, elevated PowerShell, fresh 2019/2022 server | Reference for sequencing. Bulk promotion and policy changes require independent review. 2025 outside documented baseline. |
| [ActiveDirectoryDsc](https://github.com/dsccommunity/ActiveDirectoryDsc) | Sep 24 | Open, PS 5+, AD DS and AD tooling per resource | Candidate for 2025 after functional-level and reboot tests. Directory writes have domain scope. |
| [DnsServerDsc](https://github.com/dsccommunity/DnsServerDsc) | Feb 12 | Open, PS 5+, DNS module | Candidate, check zone type and record conflicts on 2025 before use. |
| [DhcpServerDsc](https://github.com/dsccommunity/DhcpServerDsc) | Sep 17 | Open, PS 5+, DHCP module | Candidate, requires isolated subnet and authorization testing. Avoid serving leases. |
| [NetworkingDsc](https://github.com/dsccommunity/NetworkingDsc) | Aug 6 | Open, PS 4+, Windows networking cmdlets | Candidate for observation. Adapter modifications can disconnect the VM. |
| [CertificateDsc](https://github.com/dsccommunity/CertificateDsc) | Jan 22 | Open, PS 4+, certificate store and resource-specific PKI services | README cites tests on 2016/2019. No 2025 assurance. Avoid key import or export. |
| [ComputerManagementDsc](https://github.com/dsccommunity/ComputerManagementDsc) | Dec 8 | Open, PS 5+, resource-specific modules such as ScheduledTasks | Candidate. Reboots, scheduled tasks and domain joins excluded pending independent tests. |

No upstream source copied. Minimum PowerShell versions describe manifests, not a tested dependency closure. None of these ten packages is installed by the launcher. Before adopting one, pin the release and its transitive modules, review origin, signatures, release notes and advisories, then test rollback and drift on an approved disposable guest. See [DSC adapter overview](https://learn.microsoft.com/en-us/powershell/dsc/overview?view=dsc-3.0) and [role installation](https://learn.microsoft.com/en-us/windows-server/administration/server-manager/install-or-uninstall-roles-role-services-or-features).

Provider contracts follow [OpenAI structured outputs](https://platform.openai.com/docs/guides/structured-outputs), [Gemini generateContent](https://ai.google.dev/api/generate-content) and [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs). Model support depends on the deployed model and service version.


## Components actually used in the Windows build

The test host has an Intel Core i5-6400, four cores, 16 GB RAM and integrated graphics. Modest available RAM and a four-GB VM favored a quantized CPU model. No comparative ranking of other models is claimed. The 1.5B model was selected after testing real structured requests. The desired-state design borrows the inspect, apply and verify pattern from DSC. No downloaded DSC module is privileged by the product.

- [Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) Q4_K_M, Apache 2.0, revision 91cad51170dc346986eccefdc2dd33a9da36ead9. SHA-256 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e.
- [llama.cpp b13171](https://github.com/ggml-org/llama.cpp/releases/tag/b13171) CPU Windows x64, MIT plus included LLVM OpenMP terms. Original ZIP SHA-256 5d91f747a77f5418ba825ec7f6b7a51c31fdbada720a51ad6ba3c3982525fbef. Only the server and required support files are copied.
- [PyInstaller licensing](https://pyinstaller.org/en/stable/license.html) describes the bootloader exception. [Microsoft runtime prerequisites](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist?view=msvc-170) apply separately. Install prerequisites separately using an approved Microsoft distribution.
- Worker references include [New-SelfSignedCertificate](https://learn.microsoft.com/en-us/powershell/module/pki/new-selfsignedcertificate), [Set-Acl](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.security/set-acl) and [WebAdministration](https://learn.microsoft.com/en-us/powershell/module/webadministration/). The features require guest validation.
- VMware diagnostic reference for the disk utility is [Broadcom KB 1023888](https://knowledge.broadcom.com/external/article?legacyId=1023888). Hypervisor work belongs to the lab, outside the product.
