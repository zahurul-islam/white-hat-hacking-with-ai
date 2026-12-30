# The identity lab: who can become the administrator?

Kestrel Parcels is an invented company with about 90 names in its directory: people, groups, computers and programs. You receive the directory of a company that is chosen by chance. The same number gives the same company again. You start as an ordinary employee and look for the ways to the top. Then you close them, and the company must still be able to work.

This lab belongs to the section "Identity" in Chapter 22. Plan more than one evening for it. We have not measured the time, because no beginner has tried it yet.

**You need** Python 3.10 or newer. No Windows, no network, nothing to install. Everything is data on paper: the lab contains no attack tool, breaks no password and makes no false ticket. Run such searches on a real directory only with written permission.

```
python3 -m identity.new                 # writes your company into work/identity/
python3 -m identity.show SRV-BACKUP     # shows one object and its edges
python3 -m identity.mark                # marks your work, 15 points
```

You write in two files: your code in `work/identity_lab.py`, and your answers with the repair in `work/identity/answers.py`.

**There is no answer file.** Each reader has a different company, so the marker works out the truth itself. The code for that is in `identity/truth.py`, and `identity/world.py` says where the flaws are. The author's test, `identity/test_identity.py`, also shows a way to solve a company. Leave these three closed until you have finished. Python cannot stop you from looking. You would only cheat yourself. You may read `identity/cases.py`: it holds one small example for each rule.

## Part 1: The words

**A directory** is the central list of a company. It knows every person, every computer and every program, and it knows who may do what. In many companies it is Active Directory from Microsoft. The servers that hold it are called **domain controllers**. Here there is one, `DC-01`.

**A user** is the account of a person, such as `nils.berg`. In our data each user has a role: `staff` for ordinary people, `it` for the technicians, and `admin` for the second accounts that technicians use for work with great power.

**A group** collects accounts. A right that is given to the group is given to everybody in it. A group can be a member of another group, and then its people have the rights of both [1]. This is called nesting. Example: Nils is in `Dispatch`, `Dispatch` is in `All Staff`, so Nils may do what `All Staff` may do.

**A computer** has an account too. `DESK-07` is a desk computer, `SRV-FILE` is a server.

**The top** is the group `Domain Admins`. Its members administer the whole directory. By default it is also in the group of administrators on every computer that joins [1]. Whoever controls one member of this group controls the company.

**A session** means that somebody is signed in on a computer. The computer then often holds something in its memory that proves who the person is. An administrator of that computer may be able to take it and act as that person [4]. Example: an administrator signs in on the file server and forgets to sign out. Now everybody who controls the file server may become this administrator. A session does not guarantee this, it makes it possible. This lab counts the worst case.

**A ticket** is a sealed note that says who you are. The protocol is called Kerberos. When you sign in, you receive a first ticket, the ticket-granting ticket. With it you ask the domain controller for a second ticket for each service that you want to use [2]. The service opens this ticket with its own key.

**A service account** is an account for a program, such as `svc-db` for a database. A **service principal name**, SPN for short, says which service belongs to which account [3].

Here is the weak point. The ticket for a service is sealed with a key that comes from the password of the service account. Any signed-in user may ask for such a ticket. An attacker can take it home and try passwords against it, without another visit to your network. MITRE calls this Kerberoasting, T1558.003 [6]. A long random password makes the guessing hopeless. A short password from 2015 does not.

Two kinds of seal matter in this lab. AES is the modern one: `0x11` and `0x12` in the log. RC4 is the old one: `0x17` [7]. RC4 makes the guessing much cheaper. In 2026 Microsoft changed the default of its domain controllers: a service account without a setting of its own now gets AES [9]. RC4 is still possible in two cases: the account allows it by its own setting, or somebody has set a default for the whole domain that includes it. The name of that default is `DefaultDomainSupportedEncTypes`. So an account that allows RC4 is a warning sign. In step 4 you give it a place in the order of the repairs.

## Part 2: The edges

The file `directory.json` has a list called `edges`. Each edge has three parts: from, type, to. Read the arrow as "whoever controls the left side can take the right side". The names of the types come from BloodHound, the program that made such drawings famous [4].

Two types are facts about the company:

| Type | Meaning | Example |
|---|---|---|
| `MemberOf` | an account or a group belongs to a group | `nils.berg -MemberOf-> Dispatch`: Nils has the rights of Dispatch |
| `HasSession` | somebody is signed in on this computer | `SRV-FILE -HasSession-> adm-ada`: who controls the server may become adm-ada. A program has a session too: `SRV-DB -HasSession-> svc-db` means that a service runs there with the account `svc-db` |

Seven types are rights. Six of them give control:

| Type | Meaning | Example |
|---|---|---|
| `AdminTo` | is an administrator of the computer | The helpdesk repairs `DESK-07`. It can also read what is in its memory |
| `ReadLAPSPassword` | may read the password of the local administrator | LAPS gives the administrator account of each computer its own password and changes it regularly. It stores the password in Active Directory, as here, or in Entra ID [10]. Anybody who may read it can sign in to this computer as administrator |
| `ForceChangePassword` | may set a new password without knowing the old one | The helpdesk helps a driver who forgot his password. The same right lets it become the driver |
| `AddMember` | may add members to a group | A team leader adds a colleague to a project group. She can also add herself |
| `GenericAll` | full control over an object | What it allows depends on the object. On a group: change the members. On a user: set a new password. On a computer: read its LAPS password, where LAPS is used |
| `WriteDacl` | may change the list of rights of an object | Mara may only edit the list of rights of a group. She writes into it that she has full control. Now she can change the members too |

The seventh right is different. `CanRDP` lets a person sign in on a computer from far away, as an ordinary user. It opens the door, but it does not make the person an administrator there. **In this lab `CanRDP` is not a step of a path.** BloodHound does follow this edge, and warns that it does not guarantee more rights [4]. In real work you should look at both.

**The sessions of programs are simplified.** In this lab, whoever controls a server can also act as every service account that runs on it. On a real server this is often possible for an administrator, but not always: it depends on how the program and the machine are set up. Our data also shows a program as signed in all the time. BloodHound knows the edge `HasSession` between a computer and a user [4].

Whoever controls `DC-01` controls everything. In our data, an administrator has a session there, so the search finds this by itself.

## Part 3: Look before you write code

Take twenty minutes with `identity.show`. Ask for the name that `identity.new` gave you. Follow each edge that leaves it, and write the names on paper with arrows. Then go backwards: ask for `Domain Admins`, and look at the edges that arrive.

You will soon lose the overview. This is the point. In a list, every single line looks harmless. Only the path is dangerous, and a program finds it in less than a second.

## Part 4: Five functions

The marker checks exactly the rules below. If a rule fails, it prints the rule, what it wanted and what it got. Every function has to leave `directory` and `log` unchanged. The marker gives your code ten seconds in total.

### Step 1: `members(directory, group)`

Who is really in this group? Return the names in a list or a set.

- only `MemberOf` counts, at any depth of nesting
- users, services and computers count, also disabled ones; groups themselves do not
- each name appears once, in any order
- groups can stand in a circle: A in B, B in C, C in A. Your function has to come to an end
- a group without members gives an empty result
- a name that is unknown, or is not a group, raises `ValueError`. An empty answer to a typing mistake looks like good news

**If you are stuck:** keep a set of names that you have seen, and a list of groups that you still have to open. Never open a group twice.

### Step 2: `shortest_paths(directory, start, goal)`

Return every shortest path. A path is a list of edges, from the start to the goal.

- only the eight types in `CONTROL` are steps. `CanRDP` and any unknown type are not
- an edge works only in the direction of its arrow
- return all paths with the smallest number of steps, and no longer ones, in any order
- two different types between the same two objects give two paths
- an edge that is listed twice counts once
- without a path the result is an empty list
- if start and goal are the same, there is one path without steps: `[[]]`

**If you are stuck:** go out in rings. First everything that is one step away, then two steps, and so on. Mark names as seen only when a ring is complete. If you mark them earlier, you lose the second way into the same name.

### Step 3: `single_cuts(directory, start, goal)`

Which single edge closes everything, and what does it cost? Return a list of pairs: `(edge, [ids of the work that stops])`.

- an edge is in the list if no path is left without it. This includes the longer paths
- if you remove an edge that is listed twice, both are gone
- the cost names each piece of honest work that functioned before and does not function afterwards
- the cheapest cut comes first, counted by the number of ids. Equal ones may stand in any order
- if there is no path, or if no single edge is enough, the list is empty. It is also empty if start and goal are the same

The honest work is in `directory["work"]`. Each piece has `who`, `needs` and `on`. It functions if `who`, or a group that contains `who` at any depth, has an edge to `on` with one of the types in `needs`.

**If you are stuck:** a cut has to lie on every path, so it lies on the first shortest path too. Try only those edges. Work on a copy: `dict(directory, edges=[...])`.

### Step 4: `risky_services(directory)`

Which service account do you repair first? Return a list of names.

An account is in the list if all of these are true:

- its kind is `service`, it is enabled, and it has at least one name in `spns`
- it is not `managed`. In a group managed service account, the domain controllers make the password and change it by themselves [8]
- its password is older than 365 days on the date `today`, or `RC4` is in its `encryption`

The order:

1. accounts with a path to `directory["top"]`, as in step 2
2. then accounts that allow RC4
3. then the oldest password
4. then the name, in the order of the alphabet

The limit of 365 days is a rule of this lab, not of Microsoft. A long random password can be older and still be good. The directory does not tell you how long a password is, so the age is only a sign.

### Step 5: `ticket_runs(directory, log)`

An attacker who is looking for weak passwords asks for tickets to many services in a short time. Honest programs do that too. Return a dictionary: `{account: number}`.

Each line of `log.jsonl` is one event, in a shortened form. The numbers are the real ones of Windows:

| Event | Meaning |
|---|---|
| 4768 | an account asked for its first ticket [5] |
| 4769 | an account asked for a ticket to a service [7] |
| 4624 | somebody signed in on a computer. Type 2 is at the keyboard, type 10 is from far away [11] |

The rules:

- only event 4769 with the status `0x0` counts. Every other status means that no ticket was given
- only services count that are accounts of the kind `service` in the directory. `SRV-FILE$` is a computer, and `krbtgt` is the ticket office itself
- `NILS.BERG@KESTREL.EXAMPLE` and `nils.berg` are the same account. Cut at the `@` and use small letters
- a day is a date in UTC, as it is written in the log. The earliest date in the whole log is only for learning: nothing is reported there. It does not have to stand in the first line
- a service is **new** for an account on one day only: the date of its first ticket for this service. Example: Nils gets his first ticket for `svc-db` on Tuesday at 09:00. All his tickets for `svc-db` on Tuesday are new. On Wednesday they are not
- a window is ten minutes long. Exactly ten minutes still count. A window can begin at any second, and can cross midnight
- the number is the largest count of different new services in one window. Report the account only if it is 5 or more
- the lines are not in order, because two servers wrote them
- do not require RC4 in this rule. A careful attacker takes AES tickets, and here an old honest program still uses RC4
- an empty log gives an empty dictionary

Your log contains a monitor that asks for everything each hour, an old program with RC4, a person who needs many services over a whole day, a person who tries four at once, a broken program, and one run that is not honest. If you accuse one of the first five, nobody will read your next alarm.

**At work, an RC4 ticket is a warning of its own.** Microsoft advises you to watch for every type of ticket encryption other than `0x11` and `0x12` [7], and the detection of MITRE looks for `0x17` as well as for unusual numbers [6]. Write a second rule for it. Each hit is an attack, or an old program that needs a repair.

**Where this stops being true:** an attacker who asks for one ticket each hour stays below the limit. So the rule is one help, and the good password is the protection.

## Part 5: Nine questions about your company

Open `work/identity/answers.py`. The questions are in the file. Use your five functions, and `python3 -i work/identity_lab.py` if you want to try things by hand. For the questions about the computer and the administrator, you have to read the log yourself. In the log, `address` is the computer from which the request or the sign-in came. In event 4624, `computer` is the machine where the person arrived. For a sign-in from far away, these are two different machines [11].

## Part 6: The repair

Now close the ways. Write at most four changes into `REPAIR`:

```python
REPAIR = [
    ("remove", "SRV-FILE", "HasSession", "adm-ada"),
    ("add", "nils.berg", "CanRDP", "SRV-PRINT"),
]
```

This only shows the form. The marker checks:

- there are at most four changes, and every name and edge is written exactly as in the directory
- you can remove an edge only if it exists, and add it only if it does not exist. An edge from an object to itself is refused
- a new edge has to make sense: a member goes into a group, and an administrator belongs to a computer
- you cannot add a session. You can end one: the administrator signs out, and from now on uses only `ADMIN-01`
- all the honest work in the list still functions
- no account with the role `staff` has any path to `Domain Admins`. Your own start is only one of them

A repair can also do harm. So the marker judges each new edge with three more rules, in this order:

1. **No new way to the top.** Nobody may have a path to `Domain Admins` after the repair who had none before. This holds for every object, also for technicians, programs and computers.
2. **Listed work needs it.** Without the new edge, at least one piece of the honest work would stop. A right for "perhaps later" is refused, also a harmless one. If two new edges serve the same work, one of them is too many.
3. **It is not too wide.** Look at each account that gets a right through the new edge, directly or through a group. Either its own listed work needs this right, or the account had a right for the same work on the same object before. `CanRDP` from before is not enough for a right that gives control.

An example for rule 3. Three people are in a group with `AdminTo` on a server, and one of them has to sign in there. You take `AdminTo` away and give the whole group `CanRDP`. This passes: all three had more before, so nobody gains anything, and one rule for a group is easier to look after than three for people. The smallest repair is still `CanRDP` for the one person. `CanRDP` for `All Staff` fails, because dozens of people would get a new right without any work for it.

**What these rules do not see:** the marker judges only what you add. If you take away an edge that somebody needs, and the list of work does not name it, the marker does not complain. In a real company, that person calls you. The marker also does not ask who may add members to the group that you chose. Look at that yourself with `identity.show`.

If a path is left, the marker shows it. If work stops, it names the work. If a new edge does harm, it gives the number of the change and the reason.

**If you are stuck:** begin with the cut that costs nothing. Then ask which other staff accounts still have a path. One group has a great right for a small task. Take the great right away, and give the person the smallest right in `needs`. More than one repair is correct.

Then write half a page for the owner of the company: which path was open, what you changed, who has to work differently tomorrow, and what is still weak. The technicians still have ways to the top. The marker accepts this. Would you?

## Part 7: Repairs in a real company

- **Separate accounts and separate computers for administrators.** Microsoft described this for years as tiers: tier 0 for the directory, tier 1 for servers, tier 2 for desks. An account of a high tier never signs in on a computer of a lower one. The newer model speaks of planes, and tier 0 became the control plane [12]. In this lab, `ADMIN-01` and `DC-01` belong to tier 0. So does `SRV-BACKUP`, because its program can reach everything.
- **Managed accounts for services.** Where a program supports it, use a group managed service account. Where it does not, use a long random password. MITRE recommends 25 characters or more [6]. Give the account only the rights that it needs.
- **LAPS for local administrators,** so that one stolen password does not open every desk [10]. Then check who may read these passwords.
- **The group Protected Users for administrators.** Its members cannot sign in with the older protocol NTLM, cannot use RC4 for Kerberos sign-in, and their first ticket ends after four hours. Test it first, because it can lock people out. Never put service or computer accounts into it [13].

## Part 8: What is missing here

This lab teaches the idea, not the whole field. A real Active Directory also has:

- a certificate service, group policies, trust between domains, delegation of tickets, and the right to copy the whole directory with all its secrets. MITRE lists the misuse of this last right as DCSync, T1003.006 [14]
- rights that are inherited from folders, called organisational units, and entries that forbid something. Our edges only allow
- an older way to sign in, NTLM, and often a connection to Entra ID in the cloud
- thousands of objects, sessions that change every hour, and data that is already old when you read it
- events with many more fields. Ours are shortened, and the real ones come from several machines: 4768 and 4769 from the domain controllers, 4624 from the computer where somebody signs in [5, 7, 11]

**We did not run BloodHound for this book.** We used the names and the meaning of its edges from its documentation. We have not compared our search with its results. Our companies are invented by a program, so they are tidier than a real one.

### A legal practice network of your own

You can build a small directory at home. We have not built one for this book, so take this as a plan and not as a tested recipe.

1. Use a computer with enough memory for two or three virtual machines.
2. Take the trial versions from Microsoft's own page. In December 2026, Windows Server 2025 runs for 180 days and has to be activated over the internet in the first ten days [15]. Windows 11 Enterprise runs for 90 days [16]. Read the terms before you use them.
3. After installation and updates, put the machines on a private virtual network. In Hyper-V, a private switch connects only the virtual machines with each other, and not with your computer [17]. Never connect them to the network of your employer.
4. Turn the server into a domain controller with the role Active Directory Domain Services [18]. Join the Windows 11 machine. Create ten users, five groups and two service accounts, all invented.
5. Save a snapshot. Then build one path of this lab on purpose, and find it again.
6. BloodHound Community Edition is free and open source [19]. Run it there, and only there. Compare its drawing with yours.
7. Repair the path, and look for the events 4768, 4769 and 4624 in the logs.

Your own machines need no permission from anybody else. Every other directory does, also the one at your work, and also if you are its administrator.

## Sources

Read on 28 December 2026. For Microsoft products we used the pages of Microsoft, for the edges the documentation of BloodHound.

1. Active Directory security groups: https://learn.microsoft.com/en-us/windows-server/identity/ad-ds/manage/understand-security-groups and BloodHound, MemberOf: https://bloodhound.specterops.io/resources/edges/member-of
2. Ticket-granting tickets: https://learn.microsoft.com/en-us/windows/win32/secauthn/ticket-granting-tickets
3. Service principal names: https://learn.microsoft.com/en-us/windows/win32/ad/service-principal-names
4. BloodHound, the edges: https://bloodhound.specterops.io/resources/edges/overview with one page for each type, such as https://bloodhound.specterops.io/resources/edges/has-session and https://bloodhound.specterops.io/resources/edges/can-rdp
5. Event 4768: https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/auditing/event-4768
6. MITRE ATT&CK, Kerberoasting, T1558.003: https://attack.mitre.org/techniques/T1558/003/
7. Event 4769, with the types of encryption: https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/auditing/event-4769
8. Group managed service accounts: https://learn.microsoft.com/en-us/windows-server/identity/ad-ds/manage/group-managed-service-accounts/group-managed-service-accounts/group-managed-service-accounts-overview
9. Microsoft KB5073381, RC4 and service accounts: https://support.microsoft.com/en-us/kb/5073381
10. Windows LAPS: https://learn.microsoft.com/en-us/windows-server/identity/laps/laps-overview and BloodHound, ReadLAPSPassword: https://bloodhound.specterops.io/resources/edges/read-laps-password
11. Event 4624, with the types of sign-in: https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/auditing/event-4624
12. Enterprise access model and the older tiers: https://learn.microsoft.com/en-us/security/privileged-access-workstations/privileged-access-access-model
13. Protected Users: https://learn.microsoft.com/en-us/windows-server/security/credentials-protection-and-management/protected-users-security-group
14. MITRE ATT&CK, DCSync, T1003.006: https://attack.mitre.org/techniques/T1003/006/
15. Trial version of Windows Server 2025: https://www.microsoft.com/en-us/evalcenter/evaluate-windows-server-2025
16. Trial version of Windows 11 Enterprise: https://www.microsoft.com/en-us/evalcenter/evaluate-windows-11-enterprise
17. Virtual switches in Hyper-V: https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/plan/plan-hyper-v-networking-in-windows-server
18. Installing Active Directory Domain Services: https://learn.microsoft.com/en-us/windows-server/identity/ad-ds/deploy/install-active-directory-domain-services--level-100-
19. BloodHound, introduction: https://bloodhound.specterops.io/get-started/introduction
