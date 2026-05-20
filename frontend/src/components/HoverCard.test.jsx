import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { HoverCard } from "./HoverCard";

describe("HoverCard", () => {
  it("shows contributor and date", () => {
    render(<HoverCard contributor="Jane Doe" date="1/1/2026" amount={10000} />);
    expect(screen.getByText("Jane Doe")).toBeInTheDocument();
    expect(screen.getByText("1/1/2026")).toBeInTheDocument();
  });
});
