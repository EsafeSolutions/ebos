import assert from "node:assert/strict";
import test from "node:test";
import { csvCell } from "../../public/ebos/accounting.js";

test("CSV guards formula prefixes, whitespace, and control characters", () => {
	for (const value of ["=1+1", "+SUM(A1)", "-HYPERLINK(A1)", "@SUM(A1)", " =1", "\t=1", "\x00=1"]) {
		assert.ok(csvCell(value).startsWith('"\''));
	}
});
test("CSV escapes quotes, commas, and multiline notes", () => {
	assert.equal(csvCell('a"b,c\nd'), '"a""b,c\nd"');
});
test("CSV preserves numeric amounts and represents missing values", () => {
	assert.equal(csvCell(-12.5), "-12.5");
	assert.equal(csvCell(0), "0");
	assert.equal(csvCell(null), '""');
});
