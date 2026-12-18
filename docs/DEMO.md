# A seven-request simulation

Start with a fresh source checkout and select **Local rules**. Verify the Simulation badge. The automated rehearsal runs these exact requests in a temporary database. The names, addresses and organization below are synthetic.

1. “Show server inventory” establishes a baseline. Check which roles are present.
2. “Our company needs a forest named atlas.test, an OU Finance and a user named Lina in OU Finance” shows role prerequisites, a new forest, one OU and a disabled account.
3. “أنشئ مجموعة FinanceTeam في وحدة تنظيمية Finance” adds a group in the same OU.
4. “Add A record portal 10.20.0.8 atlas.test” demonstrates a DNS dependency.
5. “Create DHCP scope Office 10.20.0.30 10.20.0.60” proposes a standalone inactive scope.
6. “Check security” illustrates the limits of simulated evidence.
7. “افحص الشبكة” demonstrates Arabic input and a read request.

Review each preview before moving on. Enter SIMULATE where requested and approve in the simulator. Inspect Activity History and export one JSON report privately. Repeat a completed request to see how existing state affects the steps. An empty observation tells you nothing about the security of a live system.

For an academic comparison use the [blank worksheet](COMPARISON.csv). Start both methods from equivalent baselines, record interventions and restarts, then verify each property independently. Keep simulation and live measurements separate. Leave unobserved results blank.
