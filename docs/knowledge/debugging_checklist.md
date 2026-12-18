# Manual Debugging Checklist

Use this checklist to reason about a suspected problem. BUG HUNTER does not
execute or test submitted code, and its suggestions are not guarantees.

1. **State the expected behavior.** Describe what the program should do and
   which input is involved.
2. **Read the full error message.** Note the exception type and the most
   relevant line in your own source.
3. **Trace the values.** Check where the important values come from and how
   they change before the reported line.
4. **Check types and boundaries.** Consider empty input, missing values, zero,
   one item, and values at the allowed limits.
5. **Check names and structure.** Look for spelling and capitalization
   differences, indentation problems, missing dictionary keys, and attributes
   that may not exist.
6. **Review the smallest proposed change.** Make sure it addresses the cause
   and does not unintentionally change nearby behavior.
7. **Re-check the expected behavior.** Review relevant call sites and boundary
   cases; do not assume a suggested change is correct without verification.
8. **Protect private information.** Do not include passwords, API keys,
   personal information, or confidential code in examples or reports.
