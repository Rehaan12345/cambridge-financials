import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { MapLegend } from "./MapLegend";

describe("MapLegend", () => {
  it("renders guidance text", () => {
    render(<MapLegend />);
    expect(screen.getByText(/Employer bubbles grow/i)).toBeInTheDocument();
    expect(screen.getByText(/Donor bubbles grow/i)).toBeInTheDocument();
  });
});
