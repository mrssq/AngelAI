# Security policy

AngelAI is a single-operator academic project. Run it only on systems and networks for which you have explicit authorization. Use the simulator for demonstrations, coursework, issues and pull requests. The 1.0.x line is the current review target. There is no production support commitment.

## Report a concern privately

On GitHub use **Security → Report a vulnerability** if the repository offers it. If it is unavailable, ask the maintainer for a private channel in an issue without sharing technical details. Provide the version, mode, affected component, impact and a minimal synthetic reproduction in private. Never attach a launch URL, an API key, a real database, a directory export, a screenshot with host details or a recovery secret. Revoke any exposed credential with its issuer. Close AngelAI to invalidate a leaked launch session.

## Before running

- Start the source checkout without arguments as a normal Windows user. Confirm **Simulation**. The client demo rejects server operating systems and guest arguments and omits the PowerShell worker.
- Keep the working tree and user profile private. Use a trusted browser profile. Do not forward the loopback port, expose it through a proxy or share the console. The URL fragment authenticates a local session. Another process with access to that value can act as the operator.
- Use Local rules with synthetic tasks. Provider keys come from the process environment. A task vocabulary can still convey intent to a cloud provider. Secret detection is incomplete. Keep credentials and employee data out of prompts.
- SQLite, local diagnostic files and JSON reports can disclose actors, identifiers and infrastructure. They lack application-level encryption and tamper-resistant storage. A preview digest detects changes to reviewed inputs and does not establish publisher identity.

## Live administration

Live operation requires an authorized, isolated Windows Server lab, a reviewed build, an administrator and a tested recovery plan. Enrollment binds the installation and computer name. It does not verify network isolation. The worker accepts connected adapters. The application is not a multi-user authorization system.

Review every dependency, target, service and address. A company plan can promote a forest, create accounts, link policy, publish shares and activate DHCP. Firewall changes can affect access. Keep recovery input in the Windows secure prompt. Never weaken PowerShell policy to run the worker. Stop on a refusal or unexpected result.

A failure or restart can leave changes in place. Check actual state and recovery access before replanning. Reapproval is required. Verify client behavior, policy application, effective permissions and lease delivery independently.
