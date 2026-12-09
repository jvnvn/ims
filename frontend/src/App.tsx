import { useEffect, useState } from "react";
import { apiBase } from "./config";

type Health = {
  status: "ok" | "down";
  database: "ok" | "unreachable";
  environment: string;
  version: string;
};

type State =
  | { kind: "loading" }
  | { kind: "result"; health: Health }
  | { kind: "error" };

// Phase 0: an empty page that only asks the backend "are you running?".
// `base` is the backend address (null = no backend address was set for this build).
export function App({ base = apiBase }: { base?: string | null }) {
  const [state, setState] = useState<State>({ kind: "loading" });

  useEffect(() => {
    if (base === null) return;
    let cancelled = false;
    fetch(`${base}/api/health`)
      .then(async (response) => {
        // The backend answers 503 with the same body when its database is unreachable.
        const health = (await response.json()) as Health;
        if (!cancelled) setState({ kind: "result", health });
      })
      .catch(() => {
        if (!cancelled) setState({ kind: "error" });
      });
    return () => {
      cancelled = true;
    };
  }, [base]);

  return (
    <main style={{ fontFamily: "system-ui, sans-serif", maxWidth: 560, margin: "4rem auto" }}>
      <h1>Inventory Management System</h1>
      <p>Phase 0: setup check. There are no business features yet.</p>
      <p role="status" data-testid="health">
        {base === null && "Backend not connected. No backend address was set for this site."}
        {base !== null && state.kind === "loading" && "Checking the backend..."}
        {base !== null && state.kind === "error" && "Backend not reachable. Is it running?"}
        {base !== null &&
          state.kind === "result" &&
          (state.health.status === "ok"
            ? `Backend OK, database OK (environment: ${state.health.environment}, version ${state.health.version})`
            : "Backend is running, but it cannot reach its database.")}
      </p>
    </main>
  );
}
