---
name: connect-workstation
triggers: ["connect to the workstation", "open novnc", "ssh into the rig", "use rustdesk", "use nomachine", "how do I see the desktop"]
summary: Connect to a deployed Isaac Workstation via noVNC (browser), RustDesk (3D), or SSH (shell).
---

# connect-workstation <!-- omit in toc -->

- [Pick the right method](#pick-the-right-method)
- [noVNC (browser desktop)](#novnc-browser-desktop)
- [RustDesk (live 3D viewport)](#rustdesk-live-3d-viewport)
- [SSH (shell)](#ssh-shell)

You need a deployed, running workstation (see `deploy-workstation.skill.md`; resume a stopped one with
`./start <name>`). All connection info is also saved in `state/<name>/info.txt`.

## Pick the right method

| Want to... | Use |
|---|---|
| Click around the desktop, launch apps, open a terminal | noVNC |
| Watch the live Isaac Sim / Isaac Lab 3D viewport (rendered robots) | RustDesk |
| Run commands, read logs, launch a demo headlessly | SSH |

The 3D viewport is the key distinction: Omniverse Kit renders via a Vulkan surface that noVNC does **not**
capture, so the live 3D shows under RustDesk, not noVNC.

## noVNC (browser desktop)

```sh
./novnc <name>
```

This prints a URL of the form
`http://<ip>:6080/vnc.html?host=<ip>&port=6080&password=<vnc_password>&resize=scale`. Open it in a browser
(add `&autoconnect=true` to connect immediately). The VNC password is the one set at deploy
(`--vnc-password`, or the random value saved in `state/<name>/meta.json`). noVNC requires port 6080 to be
reachable from your IP - deploy with `--ingress-cidrs myip` so it is.

## RustDesk (live 3D viewport)

```sh
./rustdesk <name>
```

1. Install the RustDesk client from https://rustdesk.com/download and launch it.
2. Enter the address `./rustdesk` printed (the workstation public IP) under **Control Remote Desktop** and
   click **Connect**.
3. Enter the password it printed: the VNC password (`--vnc-password`, or the random value saved in
   `state/<name>/meta.json`).

RustDesk connects straight to the IP (port 21118, open to `--ingress-cidrs`), not through RustDesk's public
servers. Like VNC, that connection is not encrypted: for an encrypted session, keep the SSH tunnel command
`./rustdesk` prints running and connect the client to `127.0.0.1:21120` instead. It captures the whole screen,
3D viewport included, so this is what to use when you actually need to see rendered output. Workstations deployed before v5.0.0 have NoMachine instead (it has had no free edition
since NoMachine 10).

## SSH (shell)

```sh
./ssh <name>
```

Or directly with the saved key:

```sh
ssh -i state/<name>/key.pem -o StrictHostKeyChecking=no ubuntu@<ip>
```

Use SSH to read logs, launch a demo's `~/.local/share/isaac-automator-demos/<demo>.sh` script, or record
viewport video headlessly. Set `DISPLAY=:0` when launching GUI apps so they render on the workstation desktop.
