import { render, screen } from "@testing-library/react";import { describe, expect, it } from "vitest";import { StatusBadge } from "./status-badge";
describe("StatusBadge",()=>{it("normalizes underscores",()=>{render(<StatusBadge value="in_progress"/>);expect(screen.getByText("in progress")).toBeInTheDocument();})});
