"""Tests the loopback VPN from a-Shell, one part at a time, and says which
part is at fault: WireGuard, another app, iOS or AltStore. It uses the
connection code of the installed siboot, none of AltStore's.

    curl -fsSL https://raw.githubusercontent.com/Dookie234/siboot/main/ashell/vpntest.sh | sh
"""

import os
import sys
import time

APP = os.path.join(os.path.expanduser("~"), "Documents", ".siboot", "app")
HOST, TUNNEL = "10.7.0.1", "10.7.0.10"


def say(mark, text):
    print("[%s] %s" % (mark, text), flush=True)


def verdict(*lines):
    print("\nRESULT", flush=True)
    for line in lines:
        print("  " + line, flush=True)


def load():
    """siboot's modules: the installed build's, unless they're loaded."""
    if "siboot" not in sys.modules:
        with open(os.path.join(APP, "current"), encoding="utf-8") as f:
            sys.path.insert(0, os.path.join(APP, f.read().strip()))
    from siboot.device import session, wireguard
    from siboot.pairing import netinfo
    return session, wireguard, netinfo


def test(session, wireguard, netinfo):
    print("VPN test, takes 10 seconds to 2 minutes. Keep a-Shell open.\n", flush=True)

    # 1. Is a tunnel on?
    interfaces = netinfo.parse_ifconfig(netinfo.run_ifconfig()[0])
    addresses = [e["addr"] for i in interfaces if i["name"].startswith(("utun", "wg")) for e in i["inet"]]
    ours = TUNNEL in addresses
    other = [a for a in addresses if a.startswith("10.7.0.") and a != TUNNEL]
    if ours:
        say("OK", "1. Loopback is on in WireGuard (%s)" % TUNNEL)
    elif other:
        say("OK", "1. A loopback VPN is on (%s), but not WireGuard's Loopback" % other[0])
    else:
        say("FAIL", "1. No Loopback tunnel (VPN addresses: %s)" % (", ".join(addresses) or "none"))
        return verdict("iOS has no tunnel with Loopback's address.",
                       "WireGuard's switch is off, or the tunnel that's on isn't Loopback.conf.")

    # 2. Wi-Fi
    links = netinfo.links()
    say("OK" if links.wifi else "FAIL", "2. Wi-Fi is %s" % ("connected" if links.wifi else "not connected"))

    # 3. Can we answer WireGuard?
    server = None
    if ours:
        server = wireguard.Reflector()
        if not server.bind():
            say("FAIL", "3. Another app has WireGuard's port")
            return verdict("Something else is answering WireGuard: AltStore, SideInstaller, SideStore,",
                           "or siboot in another a-Shell window.",
                           "Swipe them all away (a-Shell too), open a-Shell and run this again.")
        say("OK", "3. WireGuard's port is free")
        server.start()

    try:
        # 4. Does the tunnel bring packets back?
        began, back = time.monotonic(), False
        while not back and time.monotonic() - began < 16:
            back = session.tcp_echo(HOST, 5)
        took = time.monotonic() - began
        if back:
            say("OK", "4. The VPN carries connections (%.1f s)" % took)
        else:
            say("FAIL", "4. Nothing comes back through the VPN")
            if server is not None and not server.status()["seen"]:
                return verdict("WireGuard is on, but sent nothing that Loopback's keys open.",
                               "Delete the tunnel in WireGuard and import Loopback.conf again.")
            return verdict("WireGuard reaches this test, but iOS drops what comes back.",
                           "That's neither you nor WireGuard's setup. Send this screen to Claude.")

        # 5. Is iOS's pairing service where AltStore first looks?
        port, answer = session.PAIRING_PORT, session.knock(HOST, session.PAIRING_PORT, 5)
        if answer == session.ANSWERED:
            say("OK", "5. iOS's pairing service answers on %d" % port)
            return verdict("YOUR VPN WORKS. You did nothing wrong.",
                           "If AltStore is still red, the bug is in AltStore.")
        say("--", "5. iOS's pairing service isn't on %d (%s)" % (port, answer))
        if not links.wifi:
            return verdict("Your VPN works, but iOS refuses this connection without Wi-Fi.", "Join Wi-Fi and run this again.")

        # 6. Then where is it?
        found = next((p for p in session.advertised_ports() if session.knock(HOST, p, 5) == session.ANSWERED), None)
        if found is None:
            say("--", "6. Searching the other ports, about a minute...")
            shown = [0]

            def progress(percent):
                if percent >= shown[0] + 20:
                    shown[0] = percent - percent % 20
                    print("       %d%%" % shown[0], flush=True)
            found = session._sweep([p for p in range(port + 1, 65536) if p != 62078], progress)
        if found is not None:
            say("OK", "6. iOS's pairing service answers on %d" % found)
            return verdict("YOUR VPN WORKS. You did nothing wrong.",
                           "iOS moved its pairing service to port %d." % found,
                           "AltStore has to find it there. If it stays red, the bug is in AltStore.")
        say("FAIL", "6. iOS's pairing service isn't on any port")
        verdict("Your VPN works, but iOS's pairing service isn't running.",
                "Turn on Developer Mode, restart the iPhone and run this again.")
    except session.NoRoute:
        verdict("The VPN stopped answering during the test. Run it again.")
    finally:
        if server is not None:
            server.stop()


def main():
    try:
        parts = load()
    except (OSError, ImportError) as e:
        return print("This test needs siboot, which isn't installed here (%s)." % e)
    test(*parts)


if __name__ == "__main__":
    main()
