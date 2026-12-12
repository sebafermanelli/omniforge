# Sources

Read on 2026-12-09.

| Practice | Source |
|---|---|
| Parameterized queries | OWASP, [Query Parameterization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Query_Parameterization_Cheat_Sheet.html) |
| Avoid calling OS commands; otherwise parameterize | OWASP, [OS Command Injection Defense Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html) |
| Application-generated file names; check the resolved path | OWASP, [File Upload Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) |
| Formula characters in CSV cells | OWASP, [CSV Injection](https://owasp.org/www-community/attacks/CSV_Injection). The page warns that Excel may strip the `'` prefix |
| Server-side fetches: schemes, internal ranges, validated address, redirects | OWASP, [SSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html). It prefers an allow-list of hosts when the product permits one |
| Redirect targets | OWASP, [Unvalidated Redirects and Forwards Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Unvalidated_Redirects_and_Forwards_Cheat_Sheet.html) |
| Allow-list of bindable fields | OWASP, [Mass Assignment Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Mass_Assignment_Cheat_Sheet.html) |
| Password hashing algorithms | OWASP, [Password Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) |
| Constant-time comparison | Python, [hmac.compare_digest](https://docs.python.org/3/library/hmac.html) |
| Same response for existing and unknown accounts | OWASP, [Forgot Password Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html); check `hv-enum` |
| Reset tokens: secure random, single use, expiring, stored securely | OWASP, [Forgot Password Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html) |
| Return only chosen properties | OWASP, [API3:2023 Broken Object Property Level Authorization](https://owasp.org/API-Security/editions/2023/en/0xa3-broken-object-property-level-authorization/) |
| No wildcard origin with credentials; explicit origin | MDN, [Cross-Origin Resource Sharing](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS) |
