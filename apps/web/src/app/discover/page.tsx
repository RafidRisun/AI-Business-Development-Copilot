import Explorer from "./Explorer";
import "./discover.css";

export const metadata = { title: "Discover · BD Copilot" };

export default async function Discover({
  searchParams,
}: {
  searchParams: Promise<{ mode?: string }>;
}) {
  const { mode } = await searchParams;
  return <Explorer initial={mode === "client" || mode === "project" ? mode : "job"} />;
}
