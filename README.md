# Last Bell

Three tickets are closed. Should a solo exhibitor open the doors? Last Bell checks which records actually cover the installed release, flags missing evidence and chooses the next check. A person makes the final call.

[41-second local replay](Last-Bell.mp4) · [Recorded Sprite result](receipt.json) · [Synthetic input](three-checks.json) · [Reader](last_bell.py)

## What ran on Fly

Built for [Fly.io Hack-mas 2026](https://fly.io/hackmas/) with coding assistance from OpenAI Codex. On 28 December the Python agent ran on a Fly Sprite. Through its [Custom API connector](https://docs.fly.io/sprites/sprites-2/connectors) it issued one GET to the GitHub Contents API for the public three-check fixture. The agent checked file type, size, Git blob identity, expected schema, release labels and completion reasons. It returned HOLD and picked captions for follow-up.

| Record | What the file actually says | Next step |
| --- | --- | --- |
| Keyboard | Completed for v2 | Review the test record |
| Captions | Completed for v1 | Check captions again on v2 |
| Offline | Closed as not planned | Carry out the missing test |

These are synthetic records in a JSON file. The receipt records the actual connector run, with the retrieval time shown in Central European time. The video and interactive page replay local examples. Neither uses live credentials. A completion record alone cannot certify accessibility or replace testing at the exhibit.

## Try it offline

Open **index.html** locally. Choose **Old evidence**, then **New problem** and **Checks recorded**. An open keyboard issue can invalidate a prior completion. Even a complete set of records yields REVIEW, never automatic approval.

Python 3.10+ uses only its standard library. From the repository root run:

    python3 -B last_bell.py
    python3 -B -m unittest -q

Optionally run **node check_demo.cjs** to check each replay and the retest controls without installing packages.

## Reproduce the connected check

Use a dedicated Fly Sprite and an approved Custom API connector. Its base URL should be the GitHub API path **https://api.github.com/repos/OWNER/last-bell-hackmas/contents**, substituting the public demo repository owner. Keep the connector restricted to that Sprite and the single read. There is no need for private repository or write access. Do not put a credential in the repo or script.

Copy last_bell.py to the Sprite. On the Sprite, run the command below and enter the internal connector base URL on one line of standard input. Use the address from the Fly dashboard ending in the connector identifier, without the file name. The program accepts only an internal Fly Custom API gateway URL and appends the fixed file name itself.

    python3 -B last_bell.py --gateway-stdin

Check the returned git_blob against **git hash-object --no-filters three-checks.json** on an unmodified copy of the exact bytes. The bundled tests also compare the stored receipt to the file. The viewer is independent of the cloud runtime. A missing connector, invalid data, redirect or transfer error stops the run without a success receipt.
