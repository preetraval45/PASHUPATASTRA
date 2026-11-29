/**
 * Content for the training games (components/games.tsx), kept as data so a
 * test can check it (games.test.ts): every round has an explanation, every
 * answer is one of its options, no pair repeats.
 *
 * Every suspicious address uses the reserved `.example` domain (RFC 2606), so
 * no game puts a live-looking malicious link on a public page. The organisation
 * in the scenarios is "Northwind" at northwind.example.
 */

export type PhishRound = {
  channel: "Email" | "Text message" | "Push notification" | "Calendar invite";
  from: string;
  subject?: string;
  body: string;
  phish: boolean;
  why: string;
};

export const PHISH_OR_LEGIT: PhishRound[] = [
  {
    channel: "Text message",
    from: "+1 (555) 0143",
    body: "USPS: your parcel is held at the depot. Pay the $1.99 redelivery fee within 24 h: usps-redelivery.example/pay",
    phish: true,
    why: "A small fee, a deadline and a link that is not the carrier's own domain. Carriers do not text you to pay redelivery fees; check tracking on the carrier's site instead.",
  },
  {
    channel: "Email",
    from: "it@northwind.example",
    subject: "Planned maintenance on Saturday",
    body: "The VPN will be unavailable on Saturday from 22:00 to 23:00 for maintenance. No action is needed.",
    phish: false,
    why: "Your own organisation's domain, no link, nothing to enter, no urgency and nothing asked of you. Messages that ask for nothing are rarely phishing.",
  },
  {
    channel: "Email",
    from: "ceo.northwind@mail.example",
    subject: "Quick favour",
    body: "Are you at your desk? I need you to buy six gift cards for a client today. Keep this between us, I'm in meetings all day.",
    phish: true,
    why: "Business email compromise: an executive's name on an outside address, gift cards, secrecy and urgency. Check by calling the person on a number you already know.",
  },
  {
    channel: "Email",
    from: "payroll@northwind.example",
    subject: "October payslip available",
    body: "Your October payslip is in the HR portal. Sign in the usual way from your bookmarks.",
    phish: false,
    why: "Internal sender, no link, and it tells you to go the usual way rather than through the message. That is how a legitimate notice reads.",
  },
  {
    channel: "Email",
    from: "Microsoft 365 <no-reply@m365-alerts.example>",
    subject: "Your password expires today",
    body: "Your password expires in 2 hours. Keep your current password here: m365-verify.example/keep",
    phish: true,
    why: "A brand name on a look-alike domain, a countdown and a sign-in link. Password changes are made from the real portal you already use, never from an emailed link.",
  },
  {
    channel: "Push notification",
    from: "Authenticator app, 03:12",
    body: "Approve sign-in to Northwind? Location: unknown.",
    phish: true,
    why: "MFA fatigue: a sign-in you did not start, in the middle of the night. Someone has your password. Deny it, then report it and change the password.",
  },
  {
    channel: "Email",
    from: "billing@acme-supplies.example",
    subject: "Updated bank details for invoice 4471",
    body: "Please note our new bank account for all future payments, starting with invoice 4471.",
    phish: true,
    why: "A change of bank details is the classic invoice fraud, even from the supplier's real domain, which may be compromised. Confirm by phone using a number from your records, not from the email.",
  },
  {
    channel: "Calendar invite",
    from: "dana@northwind.example",
    subject: "Team retro, Thursday 15:00",
    body: "Retro for the release. The meeting link is in the invite as usual.",
    phish: false,
    why: "A colleague, an expected meeting, nothing to download or sign in to. Ordinary work traffic.",
  },
  {
    channel: "Email",
    from: "docs@share-files.example",
    subject: "Q4 bonus figures",
    body: "A file has been shared with you: Q4_bonus.xlsx.html",
    phish: true,
    why: "A tempting subject and a double extension: .xlsx.html is a web page dressed as a spreadsheet, usually a fake sign-in form. Real shares come from your own document system.",
  },
  {
    channel: "Text message",
    from: "Northwind Bank",
    body: "Your new statement is ready in the app. We will never ask for your PIN or passcode.",
    phish: false,
    why: "No link and nothing to give: it points you to the app you already have. Banks do send notices like this.",
  },
  {
    channel: "Push notification",
    from: "Authenticator",
    body: "Approve sign-in? northwind.example · 02:14 · Lagos, Nigeria. This is the 14th request in five minutes.",
    phish: true,
    why: "A flood of prompts you did not start is MFA fatigue (ATT&CK T1621): the attacker already has your password and hopes you tap Approve to make it stop. Deny, and report it so the password is changed.",
  },
  {
    channel: "Email",
    from: "payroll@northwind.example",
    subject: "Your December payslip is ready",
    body: "Your payslip is available in the HR portal as usual. Sign in through the portal bookmark or hr.northwind.example.",
    phish: false,
    why: "Your own domain, no attachment, no link to click, and it tells you to use the bookmark you already have. A real notice points you to the place you already go.",
  },
  {
    channel: "Email",
    from: "docusign@sign-docs.example",
    subject: "Northwind: contract awaiting your signature",
    body: "Scan the QR code to review and sign the document on your phone. The request expires today.",
    phish: true,
    why: "A QR code instead of a link hides the address from email filters and moves you to a phone outside the company's protections. The sender is not DocuSign's domain, and the deadline adds pressure.",
  },
  {
    channel: "Calendar invite",
    from: "external.recruiter@talent-hub.example",
    subject: "Interview follow-up: please confirm",
    body: "Open the attached 'role-details.html' to confirm your time slot with your Microsoft 365 sign-in.",
    phish: true,
    why: "An HTML attachment that asks for your sign-in is a credential-harvesting page carried with the message. Calendar invites are used because they land on the calendar even when the email is ignored.",
  },
  {
    channel: "Text message",
    from: "Northwind IT (555) 0100",
    body: "This is IT. We are migrating your mailbox tonight. Reply with the 6-digit code we just sent so we can verify you.",
    phish: true,
    why: "No real IT team asks for a one-time code. The code is the second factor; whoever has it can finish signing in as you.",
  },
  {
    channel: "Email",
    from: "noreply@github.com",
    subject: "[GitHub] A new SSH key was added to your account",
    body: "If you added this key, you can ignore this email. If not, review your account's security settings at github.com/settings/keys.",
    phish: false,
    why: "The sender is GitHub's real domain, the link points to github.com itself, and it asks you to do nothing unless the change was not yours. If in doubt, open the site from a bookmark rather than the email.",
  },
];

export type UrlRound = { url: string; options: string[]; answer: number; why: string };

export const URL_DETECTIVE: UrlRound[] = [
  {
    url: "https://paypal.com.account-verify.example/login",
    options: ["paypal.com", "account-verify.example", "login"],
    answer: 1,
    why: "The domain is read right to left from the first single slash: …account-verify.example. Everything before it, including paypal.com, is just a subdomain the attacker chose.",
  },
  {
    url: "https://login.microsoftonline.com/common/oauth2",
    options: ["microsoftonline.com", "login.com", "common"],
    answer: 0,
    why: "login is a subdomain of microsoftonline.com, Microsoft's real sign-in domain. The path after the slash does not change where you are.",
  },
  {
    url: "https://www.google.com@evil-login.example/",
    options: ["google.com", "evil-login.example", "www.google.com"],
    answer: 1,
    why: "Text before an @ in a web address is a user name, and the browser ignores it. The site is evil-login.example.",
  },
  {
    url: "https://northwind.example.secure-sso.example/auth",
    options: ["northwind.example", "secure-sso.example", "auth"],
    answer: 1,
    why: "Your company's name at the start is a subdomain. The registered domain is the last part before the path: secure-sso.example.",
  },
  {
    url: "https://docs.google.com/forms/d/e/1FAIpQL/viewform",
    options: ["google.com, and the form inside it was made by Google", "google.com, but anyone can make a form there", "forms.com"],
    answer: 1,
    why: "The domain is genuinely Google's, but anyone can build a form on it. A form asking for your work password is phishing wherever it is hosted.",
  },
  {
    url: "https://bit.ly/3Kx9qZt",
    options: ["bit.ly, and it is safe", "Unknown: a shortener hides the destination", "3Kx9qZt.com"],
    answer: 1,
    why: "A link shortener only redirects. You cannot tell where it goes until you expand it with a preview service, so treat it as unknown.",
  },
  {
    url: "https://xn--northwnd-g8a.example/login",
    options: ["northwind.example", "A look-alike domain written in punycode", "login"],
    answer: 1,
    why: "xn-- marks punycode: the domain contains a non-Latin letter that can look identical to a Latin one. Browsers sometimes show it decoded, so it reads like the real name. It is a different domain.",
  },
  {
    url: "https://sso.northwind.example.auth-check.example/?next=https://northwind.example",
    options: ["northwind.example", "auth-check.example", "sso.northwind.example"],
    answer: 1,
    why: "A real address inside the query string after ? is only text the page receives. The site you are on is still the registered domain before the path: auth-check.example.",
  },
  {
    url: "https://northwind.example/reset?token=8f2c",
    options: ["northwind.example", "reset.example", "token.example"],
    answer: 0,
    why: "The domain is northwind.example; /reset and ?token=… are the path and query on that same site. A real link can look exactly like this, which is why the domain is the part to read.",
  },
  {
    url: "http://203.0.113.7/office365/signin.php",
    options: ["office365.com", "A bare IP address, not Microsoft", "signin.php"],
    answer: 1,
    why: "A sign-in page on a raw IP address, over plain http, is not a real Microsoft service. The words office365 and signin are only folder and file names the attacker picked.",
  },
];

export type PasswordDuel = { a: string; b: string; stronger: "a" | "b"; why: string };

export const PASSWORD_DUELS: PasswordDuel[] = [
  {
    a: "P@ssw0rd!",
    b: "orbit pencil velvet drum",
    stronger: "b",
    why: "Swapping letters for symbols is the first trick cracking tools try. Four random words are far longer and are not in any list of common passwords.",
  },
  {
    a: "dragon",
    b: "dragon-lamp-river-oak",
    stronger: "b",
    why: "Length matters most. One common word falls in seconds; four random words take a guesser vastly longer.",
  },
  {
    a: "123456789012",
    b: "k9#vQ2!mZ",
    stronger: "b",
    why: "A digit run is among the first patterns any guesser tries, however long. Nine random characters from a large set are not.",
  },
  {
    a: "John1985",
    b: "j8$Rw!t2Qp",
    stronger: "b",
    why: "A name and a birth year are easy to guess and often public. Random characters are not tied to anything about you.",
  },
  {
    a: "One strong password used on every site",
    b: "A different password for every site, kept in a password manager",
    stronger: "b",
    why: "Reuse turns one breach into many: attackers try leaked passwords everywhere (credential stuffing). Unique passwords contain the damage.",
  },
  {
    a: "Summer2025!",
    b: "a password manager's 20 random characters",
    stronger: "b",
    why: "Season plus year plus ! is one of the most guessed patterns. Generated passwords have no pattern to guess.",
  },
  {
    a: "Northwind2025",
    b: "correct horse battery staple, plus MFA",
    stronger: "b",
    why: "Company name plus year is one of the first guesses in any spray. A long passphrase behind MFA means a guessed or stolen password alone is not enough.",
  },
  {
    a: "A password you change every 30 days",
    b: "A long unique password you change when there is a sign it leaked",
    stronger: "b",
    why: "NIST SP 800-63B advises against forced periodic changes: people respond with predictable variations (Spring1!, Summer1!). Change on evidence of compromise instead.",
  },
  {
    a: "SMS one-time codes",
    b: "A FIDO2 security key or passkey",
    stronger: "b",
    why: "SMS codes can be phished, intercepted or moved by SIM swapping. A security key or passkey is bound to the real site's domain, so a phishing page cannot use it.",
  },
  {
    a: "qwertyuiop",
    b: "tide-mosaic-lantern-quill-87",
    stronger: "b",
    why: "Keyboard walks are in every cracking word list. Five random words plus digits give length with no pattern to guess.",
  },
];

export type MatchPair = { term: string; meaning: string };

export const MATCH_PAIRS: MatchPair[] = [
  { term: "Phishing", meaning: "A fake message that tricks you into giving access" },
  { term: "Ransomware", meaning: "Encrypts files and demands payment" },
  { term: "MFA", meaning: "A second proof of identity besides the password" },
  { term: "Patch", meaning: "A fix for a known software flaw" },
  { term: "Firewall", meaning: "Filters network traffic by rules" },
  { term: "Zero-day", meaning: "A flaw with no fix available yet" },
  { term: "Botnet", meaning: "Many infected devices run by one controller" },
  { term: "Social engineering", meaning: "Manipulating people rather than systems" },
  { term: "Backup", meaning: "A copy kept so data can be restored" },
  { term: "Least privilege", meaning: "Only the access a job actually needs" },
  { term: "EDR", meaning: "Records endpoint behaviour so responders can investigate and isolate" },
  { term: "SIEM", meaning: "Collects and correlates logs from many systems" },
  { term: "IOC", meaning: "An artefact such as a hash or domain that shows an intrusion" },
  { term: "Lateral movement", meaning: "Spreading from the first machine to others" },
  { term: "Beaconing", meaning: "Malware calling home on a regular schedule" },
  { term: "Credential stuffing", meaning: "Replaying passwords leaked from another site" },
  { term: "Exfiltration", meaning: "Stealing data out of the network" },
  { term: "Sandbox", meaning: "An isolated place to run something suspicious safely" },
];

/** Log detective: read one log line, say what it shows. Event IDs are Microsoft's (Windows Security
 *  and System logs) and Sysmon's; techniques are MITRE ATT&CK's. */
export type LogRound = { source: string; log: string; options: string[]; answer: number; why: string };

export const LOG_DETECTIVE: LogRound[] = [
  {
    source: "Windows Security log",
    log: "EventID=4625  TargetUserName=administrator  LogonType=3  IpAddress=203.0.113.40  FailureReason=Unknown user name or bad password  (x312 in 4 min)",
    options: ["Successful logons", "A password-guessing attack over the network", "A scheduled task", "A cleared log"],
    answer: 1,
    why: "4625 is a failed logon; type 3 is a network logon. Hundreds against one account from one outside address in minutes is brute force (T1110.001). Look next for a 4624 success from the same address.",
  },
  {
    source: "Windows Security log",
    log: "EventID=1102  SubjectUserName=svc_backup  Message=The audit log was cleared.",
    options: ["Normal log rotation", "Someone cleared the Security log, a classic way to hide activity", "A backup completed", "A new user was created"],
    answer: 1,
    why: "1102 means the Security log was cleared. Logs roll over on their own; clearing them is a deliberate act, usually to remove evidence (T1070.001). Treat it as a high-priority alert.",
  },
  {
    source: "Windows System log",
    log: "EventID=7045  ServiceName=WinSvcUpd  ImagePath=C:\\Users\\Public\\upd.exe  StartType=auto start",
    options: ["A Windows update", "A new service installed from a user-writable folder", "A user signed in", "A firewall rule change"],
    answer: 1,
    why: "7045 records a newly installed service. One that runs from C:\\Users\\Public and starts automatically is a common persistence trick (T1543.003). Real Windows services live under System32 or Program Files.",
  },
  {
    source: "Sysmon",
    log: "EventID=10  SourceImage=C:\\Temp\\x.exe  TargetImage=C:\\Windows\\System32\\lsass.exe  GrantedAccess=0x1010",
    options: ["Credential dumping from LSASS memory", "A browser update", "DNS lookup", "Printer installation"],
    answer: 0,
    why: "Sysmon event 10 is one process opening another. An unknown program in C:\\Temp reading lsass.exe, which holds credentials in memory, is OS Credential Dumping: LSASS Memory (T1003.001).",
  },
  {
    source: "Windows Security log",
    log: "EventID=4688  NewProcessName=powershell.exe  ParentProcessName=WINWORD.EXE  CommandLine=powershell -nop -w hidden -enc SQBFAFgA...",
    options: ["A user opened PowerShell to work", "A Word document started hidden, encoded PowerShell", "Word saved a file", "An antivirus scan"],
    answer: 1,
    why: "4688 is process creation. Word starting PowerShell, hidden and with an encoded command, is the signature of a malicious macro (T1204.002, then T1059.001). Isolate the host and find the document.",
  },
  {
    source: "Windows Security log",
    log: "EventID=4769  ServiceName=svc_sql  TicketEncryptionType=0x17  ClientAddress=10.0.4.22  (x58 different services in 1 min)",
    options: ["Kerberoasting: service tickets requested to crack offline", "Users printing", "Normal sign-ins", "A password change"],
    answer: 0,
    why: "4769 is a Kerberos service-ticket request; 0x17 is RC4 encryption, the weak kind attackers ask for. Many services in a minute from one client is Kerberoasting (T1558.003): the tickets are cracked offline for service-account passwords.",
  },
  {
    source: "Windows Security log",
    log: "EventID=4720  TargetUserName=helpdesk2  SubjectUserName=j.rivera   then   EventID=4732  Group=Administrators  Member=helpdesk2",
    options: ["A routine password reset", "A new account created and made a local administrator", "A user locked out", "A group deleted"],
    answer: 1,
    why: "4720 is a user account created; 4732 adds a member to a security-enabled local group. A new admin account, made by an ordinary user's account, is persistence (T1136.001, T1098) unless a change ticket says otherwise.",
  },
  {
    source: "Sysmon",
    log: "EventID=22  Image=rundll32.exe  QueryName=a8f3k2x9q1.cdn-sync.example  (every 60 s, 1,440 queries in a day)",
    options: ["Normal web browsing", "Regular DNS lookups of random names: likely DNS beaconing or tunnelling", "A software update check", "A printer discovering the network"],
    answer: 1,
    why: "Sysmon 22 is a DNS query. rundll32 resolving random-looking names to one domain every minute is command and control over DNS (T1071.004). Real software uses stable, known names.",
  },
  {
    source: "Windows Security log",
    log: "EventID=4624  TargetUserName=j.rivera  LogonType=10  IpAddress=198.51.100.23  WorkstationName=-  Time=03:12",
    options: ["An RDP logon from an outside address at night", "A console logon at the desk", "A service starting", "A failed logon"],
    answer: 0,
    why: "Logon type 10 is RemoteInteractive, which is RDP. A remote session from an external address at 03:12, for someone who works days, needs checking against VPN records and the user (T1021.001).",
  },
  {
    source: "Linux auth.log",
    log: "sshd[2211]: Accepted password for root from 203.0.113.91 port 51874 ssh2  (after 2,104 'Failed password' lines)",
    options: ["A scheduled backup", "SSH brute force that succeeded as root", "A key rotation", "A software update"],
    answer: 1,
    why: "Thousands of failures followed by 'Accepted password for root' from the same address is a successful brute force. Root logins with passwords over SSH should be disabled; isolate the host and assume it is compromised.",
  },
];

/** First move: an incident in two lines, and the first thing to do. */
export type MoveRound = { situation: string; options: string[]; answer: number; why: string };

export const FIRST_MOVE: MoveRound[] = [
  {
    situation: "A user says they typed their password into a page that looked like the company sign-in, ten minutes ago.",
    options: ["Tell them not to worry if nothing happened", "Reset the password and revoke their active sessions", "Reimage their laptop", "Block the whole internet"],
    answer: 1,
    why: "The password is exposed, and an attacker may already hold a session. Reset it from the real site and revoke sessions, then check sign-in logs, MFA methods and inbox rules for changes.",
  },
  {
    situation: "Files on a shared drive are being renamed to .locked, right now, from one workstation's account.",
    options: ["Wait to see how far it spreads", "Isolate the workstation from the network", "Pay the ransom", "Restore the share from backup immediately"],
    answer: 1,
    why: "Containment first: cutting the workstation off stops it encrypting more. Restoring while it is still running only gives it fresh files to encrypt.",
  },
  {
    situation: "An alert says a server talks to an IP address that is on a two-year-old threat feed. Nothing else is unusual.",
    options: ["Isolate the server", "Check what the address is today and what the connection was", "Reinstall the server", "Ignore all threat feeds"],
    answer: 1,
    why: "Indicators expire: addresses get reassigned, often to cloud services. Check current ownership, the process that connected and other evidence before acting on an old indicator.",
  },
  {
    situation: "You find a forwarding rule in the CFO's mailbox sending all mail to an outside address. Nobody remembers creating it.",
    options: ["Delete the rule and close the ticket", "Treat it as account compromise: revoke sessions, remove the rule, review sign-ins", "Email the CFO to ask", "Block the outside domain only"],
    answer: 1,
    why: "A hidden forwarding rule is how attackers keep reading mail after getting in (T1114.003). The rule is a symptom; the compromised account is the incident.",
  },
  {
    situation: "A critical vulnerability in your VPN appliance was just added to CISA's Known Exploited Vulnerabilities catalogue.",
    options: ["Patch in the next quarterly window", "Patch or mitigate now, then check for signs it was already exploited", "Wait for a working exploit to appear", "Turn off logging to save space"],
    answer: 1,
    why: "KEV means it is being exploited in the wild. Edge devices are prime targets, so mitigate now and look back through logs, because the attacker may have arrived before the patch.",
  },
  {
    situation: "Your EDR flags credential dumping on a domain controller.",
    options: ["Reset only the user who was logged in", "Treat the domain as compromised: contain, preserve evidence, plan a coordinated credential reset", "Reboot the domain controller", "Uninstall the EDR agent"],
    answer: 1,
    why: "Credentials taken from a domain controller can include every account's hashes and the krbtgt secret. Resetting one user is not enough; plan a coordinated reset, including krbtgt twice.",
  },
  {
    situation: "A developer reports that an access key for your cloud account was pushed to a public code repository an hour ago.",
    options: ["Delete the commit and move on", "Revoke the key now, then review what it was used for", "Make the repository private", "Rotate it next week"],
    answer: 1,
    why: "Public repositories are scanned for keys within minutes. Deleting the commit does not undo the exposure; revoke the key first, then check the cloud audit logs for its use.",
  },
  {
    situation: "One laptop beacons every 60 seconds to a domain registered three days ago, and it has started connecting to file servers it never used.",
    options: ["Watch it for another week", "Isolate the laptop, then scope which other hosts talk to the same domain", "Reset the user's password only", "Block port 443 everywhere"],
    answer: 1,
    why: "Beaconing plus new internal connections is command and control with lateral movement. Isolate the source, then search for the same domain elsewhere before declaring the scope.",
  },
];

/** A shuffled copy, seeded so a round is the same on server and client. */
export function shuffled<T>(items: readonly T[], seed: number): T[] {
  const out = [...items];
  let s = seed >>> 0 || 1;
  for (let i = out.length - 1; i > 0; i--) {
    s = Math.imul(s ^ (s >>> 15), 2246822519) >>> 0;
    s = (s ^ (s >>> 13)) >>> 0;
    const j = s % (i + 1);
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}
