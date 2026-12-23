import { api, ApiError, type Schema } from "@/lib/api";

export async function GET(request: Request) {
  const everywhere = new URL(request.url).searchParams.get("everywhere") === "true";
  const headers = { "Cache-Control": "private, no-store" };
  try {
    const data = await api<Schema["Discovery"]>(
      "/v1/discover?everywhere=" + everywhere,
    );
    return Response.json(data, { headers });
  } catch (error) {
    return new Response(null, {
      headers,
      status: error instanceof ApiError ? error.status : 503,
    });
  }
}
