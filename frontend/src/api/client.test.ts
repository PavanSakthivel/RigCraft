import { describe, expect, it, vi } from "vitest";

import { ApiError, API_URL, api } from "./client";

function respond(status: number, body: unknown) {
  return vi.fn(async () => new Response(JSON.stringify(body), { status }));
}

describe("api client", () => {
  it("posts JSON and returns the parsed body", async () => {
    const fetchMock = respond(200, { compatible: true });
    vi.stubGlobal("fetch", fetchMock);

    const result = await api.analyze({ part_slugs: ["a", "b"], radiator_position: "top" });

    expect(result).toEqual({ compatible: true });
    const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe(`${API_URL}/analyze`);
    expect(init.method).toBe("POST");
    expect(JSON.parse(String(init.body))).toEqual({ part_slugs: ["a", "b"], radiator_position: "top" });
  });

  it("builds query strings and leaves out empty values", async () => {
    const fetchMock = respond(200, []);
    vi.stubGlobal("fetch", fetchMock);

    await api.listParts("gpu");
    await api.listParts();
    await api.adviseBuild("abc", { monitor_w: null, ups_runtime_margin: 1.5 });

    const urls = fetchMock.mock.calls.map((c) => (c as unknown as [string])[0]);
    expect(urls).toEqual([
      `${API_URL}/parts?category=gpu`,
      `${API_URL}/parts`,
      `${API_URL}/builds/abc/advise?ups_runtime_margin=1.5`,
    ]);
  });

  it("turns FastAPI's detail into the error message", async () => {
    vi.stubGlobal("fetch", respond(422, { detail: "No part with slug: nope" }));

    await expect(api.analyze({ part_slugs: ["nope"] })).rejects.toEqual(
      new ApiError(422, "No part with slug: nope"),
    );
  });

  it("joins validation errors", async () => {
    vi.stubGlobal("fetch", respond(422, { detail: [{ msg: "too short" }, { msg: "bad value" }] }));

    await expect(api.saveBuild({ part_slugs: [] })).rejects.toThrow("too short; bad value");
  });

  it("says the backend can't be reached when fetch fails", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => Promise.reject(new TypeError("Failed to fetch"))));

    await expect(api.presets()).rejects.toThrow(/Can't reach the RigCraft API/);
  });

  it("escapes slugs in paths", async () => {
    const fetchMock = respond(200, {});
    vi.stubGlobal("fetch", fetchMock);

    await api.getBuild("a/b");

    expect((fetchMock.mock.calls[0] as unknown as [string])[0]).toBe(`${API_URL}/builds/a%2Fb`);
  });
});
