import { api } from "@/lib/api";
import { filterQuery } from "../Board";

export async function GET(request: Request) {
  const filters = filterQuery(
    Object.fromEntries(new URL(request.url).searchParams),
  );
  try {
    const csv = await api<ArrayBuffer>("/v1/pipeline.csv?" + filters);
    return new Response(csv, {
      headers: {
        "Content-Disposition": 'attachment; filename="pipeline.csv"',
        "Content-Type": "text/csv; charset=utf-8",
        "Cache-Control": "private, no-store",
      },
    });
  } catch {
    return new Response(
      "Export unavailable. Refresh the pipeline and check filters.",
      { status: 503 },
    );
  }
}
