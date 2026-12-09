import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import { App } from "./App";
import { resolveApiBase } from "./config";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("shows the backend as OK when the health check succeeds", async () => {
  const fetchMock = vi.fn().mockResolvedValue({
    json: () =>
      Promise.resolve({ status: "ok", database: "ok", environment: "test", version: "0.0.1" }),
  });
  vi.stubGlobal("fetch", fetchMock);
  render(<App base="https://backend.example" />);
  expect(await screen.findByText(/Backend OK, database OK/)).toBeTruthy();
  expect(fetchMock).toHaveBeenCalledWith("https://backend.example/api/health");
});

test("tells the user when the backend cannot be reached", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));
  render(<App base="" />);
  expect(await screen.findByText(/Backend not reachable/)).toBeTruthy();
});

test("shows 'backend not connected' and makes no request when no backend address is set", () => {
  const fetchMock = vi.fn();
  vi.stubGlobal("fetch", fetchMock);
  render(<App base={null} />);
  expect(screen.getByText(/Backend not connected/)).toBeTruthy();
  expect(fetchMock).not.toHaveBeenCalled();
});

test("backend address: uses the build setting, local proxy in dev, none in a built site", () => {
  expect(resolveApiBase({ VITE_API_URL: "https://b.example/", DEV: false })).toBe(
    "https://b.example",
  );
  expect(resolveApiBase({ DEV: true })).toBe("");
  expect(resolveApiBase({ DEV: false })).toBeNull();
  expect(resolveApiBase({ VITE_API_URL: "  ", DEV: false })).toBeNull();
});
