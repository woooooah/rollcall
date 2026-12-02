import { describe, expect, it } from "vitest";
import { errorMessage, filenameFromDisposition } from "./client.js";

describe("errorMessage", () => {
  it("returns the detail message from the API", () => {
    expect(errorMessage({ data: { detail: "Incorrect email or password." } })).toBe("Incorrect email or password.");
  });
});

describe("filenameFromDisposition", () => {
  it("returns the quoted file name from the header", () => {
    expect(filenameFromDisposition('attachment; filename="uvod-v-python.ics"', "lesson.ics")).toBe(
      "uvod-v-python.ics",
    );
  });

  it("returns an unquoted file name from the header", () => {
    expect(filenameFromDisposition("attachment; filename=lesson-7.ics", "lesson.ics")).toBe("lesson-7.ics");
  });

  it("returns the fallback when the header is missing", () => {
    expect(filenameFromDisposition(null, "lesson.ics")).toBe("lesson.ics");
  });
});
