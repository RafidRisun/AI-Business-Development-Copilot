import { api } from "@/lib/api";

export async function GET() {
  try {
    await api("/v1/target");
    return Response.json({ ready: true });
  } catch {
    return Response.json({ ready: false }, { status: 503 });
  }
}
