import { test, expect } from "@playwright/test";
import { examples } from "../../ui/data";
const launchURL = "http://127.0.0.1:8473/#" + process.env.ANGEL_TEST_SESSION;

test.beforeEach(async ({ page }) => {
  await page.goto(launchURL);
  await expect(page.locator("textarea")).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
});
test("home and mobile rtl", async ({ page }) => {
  await page.screenshot({ path: ".local/home.png" });
  await page.getByRole("button", { name: "العربية" }).click();
  await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
  await page.getByRole("button", { name: "تغيير المظهر" }).click();
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.locator("aside")).toHaveCount(0);
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: ".local/mobile.png" });
  await page.locator("textarea").fill("افحص الشبكة");
  await page.locator("textarea").press("Enter");
  await expect(
    page.getByText("بانتظار الموافقة", { exact: true }),
  ).toBeVisible();
  await page.getByText("إلغاء", { exact: true }).click();
  await expect(page.getByText("ألغيت").first()).toBeVisible();
});
test("approval, evidence, history and download", async ({ page }) => {
  await page.getByText("Configure DNS").click();
  await page.locator("textarea").press("Enter");
  const approve = page.getByText("Approve simulation");
  await expect(approve).toBeDisabled();
  await page.locator("input").fill("SIMULATE");
  await approve.click();
  await expect(page.getByText("Simulation complete").first()).toBeVisible();
  await page.getByText("Activity History").click();
  await expect(page.locator(".row").first()).toContainText("Install DNS");
  await page.getByText("Reports", { exact: true }).click();
  const download = page.waitForEvent("download");
  await page.getByLabel("JSON").first().click();
  expect((await download).suggestedFilename()).toContain("SIMULATION");
});
test("follow-up and refusal", async ({ page }) => {
  const area = page.locator("textarea");
  await area.fill("Create user password=example");
  await area.press("Enter");
  await expect(page.getByRole("alert")).toContainText("Remove credentials");
  await area.fill("Create DNS zone");
  await area.press("Enter");
  await expect(
    page.getByText("Please provide", { exact: false }),
  ).toBeVisible();
  await area.fill("campus.test");
  await area.press("Enter");
  await expect(page.locator("code")).toContainText("campus.test");
});
test("both languages of every catalog example produce the intended task", async ({
  page,
}) => {
  const launcher = new URL(launchURL);
  for (const [key, values] of Object.entries(examples)) {
    for (const message of [values[2], values[5]]) {
      const response = await page.request.post(launcher.origin + "/api/plans", {
        headers: { Authorization: "Bearer " + launcher.hash.slice(1) },
        data: { text: message, conversation: crypto.randomUUID() },
      });
      expect(response.status(), message).toBe(200);
      const p = await response.json();
      const step = p.steps?.at(-1);
      expect(step?.args.role || step?.kind, message).toBe(key);
    }
  }
});
test("About distinguishes development and academic roles in both languages", async ({ page }) => {
  await page.getByRole("button", { name: "About", exact: true }).click();
  const main = page.locator("main");
  await expect(main.locator("h4 + .fact")).toHaveText([
    /Wadee Firas Al-Arja/,
    /Saber Thawabteh/,
  ]);
  await expect(main.getByText(/Jawad Fawara/)).toBeVisible();
  await expect(main.getByText(/Eng. Ibrahim Al-Sharif/)).toBeVisible();
  await expect(main.locator("h4")).toHaveText([
    "Project creator and lead developer",
    "Academic team members",
  ]);
  await page.getByRole("button", { name: "العربية" }).click();
  await expect(main.locator("h4")).toHaveText([
    "منشئ المشروع والمطوّر الرئيسي",
    "أعضاء الفريق الأكاديمي",
  ]);
});

test("every navigation destination", async ({ page }) => {
  const items = page.locator("aside nav button,aside footer button");
  expect(await items.count()).toBe(15);
  for (const [i,item] of (await items.all()).entries()) {
    await item.click();
    await expect(page.locator("header strong")).toHaveText(
      await item.innerText(),
    );
    await expect(page.locator("main")).not.toBeEmpty();
    await page.screenshot({path:".local/delivery/screens/page-"+String(i+1).padStart(2,"0")+".png"});
  }
});

test("company setup asks for a range and renders a coherent proposal",async({page})=>{
  await page.getByRole("button",{name:"Company setup"}).click();
  await expect(page.locator("textarea")).toHaveValue(/Accounting departments/);
  await page.locator("textarea").press("Enter");
  await expect(page.getByText("DHCP start and end IPv4")).toBeVisible();
  await page.screenshot({path:".local/delivery/screens/company-input.png"});
  await page.locator("textarea").fill("10.42.0.100 10.42.0.149");
  await page.locator("textarea").press("Enter");
  await expect(page.getByText("Create encrypted SMB share",{exact:true})).toHaveCount(3);
  await expect(page.getByText("Stage employee accounts",{exact:true})).toHaveCount(3);
  await expect(page.getByText("accounting-001 … accounting-010")).toBeVisible();
  await expect(page.getByText("Approve simulation")).toBeDisabled();
  await page.screenshot({path:".local/delivery/screens/company-plan.png"});
  await page.getByRole("button",{name:"Cancel",exact:true}).click();
  await expect(page.getByText("Cancelled",{exact:true}).first()).toBeVisible();
});
