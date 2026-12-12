# Brief format

Use UTF-8 JSON without a BOM. The root is an object with these required fields.

- `schema_version` is integer 1 and `synthetic` is a boolean.
- `offer`, `icp` (ideal customer profile), and `main_channel` are nonblank strings.
- `price` is a nonblank string or null when no price is supplied.
- `proof` is an array of records with `id`, nonblank `excerpt`, and nonblank
  `source`. Supply an empty array when proof is unavailable.

Optional fields are `constraints` (string), `pages` (records with `id` and
optional string `title`, `description`, and `h1`), `competitors` (records
with `id`, nonblank `name` and `source`, and optional string `excerpt`),
and `candidate_claims` (records with `id`, nonblank `text`, and optional
`proof_id`). For candidate claims, `UNPROVEN` means the proof ID is omitted,
identifies no proof record, or links to different text. Omitted or empty page
and competitor arrays yield missing-input reports.

IDs match `[a-z][a-z0-9_-]{0,63}` and are unique within each array. Blankness
uses Unicode whitespace trimming. Duplicate keys, unknown fields, nonstandard
JSON constants, and unpaired surrogates are invalid. Limits are 256 KiB,
eight nested object or array levels including the root, 64 entries per array,
and 4,096 Unicode code points per text value.
