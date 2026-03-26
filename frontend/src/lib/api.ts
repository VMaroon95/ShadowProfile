const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function startScan(url: string, depth: "standard" | "deep" = "standard") {
  const res = await fetch(`${API}/api/scan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url, depth }),
  });
  return res.json();
}

export async function getScanStatus(scanId: string) {
  const res = await fetch(`${API}/api/scan/${scanId}/status`);
  return res.json();
}

export async function getResults(scanId: string) {
  const res = await fetch(`${API}/api/results/${scanId}`);
  return res.json();
}

export async function generatePoison(text: string, mode: string) {
  const res = await fetch(`${API}/api/poison`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, mode }),
  });
  return res.json();
}
