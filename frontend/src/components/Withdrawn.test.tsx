import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, within } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router-dom";
import * as client from "../api/client";
import { acledContentEnabled } from "../lib/flags";
import { routes } from "../routes";

// Withdrawn 2026-11: with the flag off (the default build), the ledger and the findings are
// replaced by a notice, and none of their API calls is made.
let timeline: ReturnType<typeof vi.spyOn>;
let findings: ReturnType<typeof vi.spyOn>;
let finding: ReturnType<typeof vi.spyOn>;

beforeEach(() => {
  vi.spyOn(client, "getHealth").mockResolvedValue({ snapshot_version: "x" } as client.Health);
  timeline = vi.spyOn(client, "getTimeline");
  findings = vi.spyOn(client, "listFindings");
  finding = vi.spyOn(client, "getFinding");
});
afterEach(() => vi.restoreAllMocks());

describe("withdrawal notice", () => {
  it("is the default build", () => {
    expect(acledContentEnabled).toBe(false);
  });

  it.each(["/", "/findings", "/findings/some-finding"])("replaces %s with the notice", (path) => {
    render(<RouterProvider router={createMemoryRouter(routes, { initialEntries: [path] })} />);
    expect(screen.getByRole("heading", { level: 1, name: "Findings withdrawn" })).toBeInTheDocument();
    const main = within(screen.getByRole("main"));
    expect(main.getByText(/were withdrawn in November 2026\. CLIO no longer uses ACLED data\./)).toBeInTheDocument();
    expect(main.getByText(/rebuilt on network-measurement data only/)).toBeInTheDocument();
    expect(timeline).not.toHaveBeenCalled();
    expect(findings).not.toHaveBeenCalled();
    expect(finding).not.toHaveBeenCalled();
  });

  it("says so in the footer", () => {
    render(<RouterProvider router={createMemoryRouter(routes, { initialEntries: ["/"] })} />);
    expect(screen.getByRole("contentinfo")).toHaveTextContent("Google Transparency data is no longer published");
  });
});
