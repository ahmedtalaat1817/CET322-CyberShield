# CyberShield — master handover

December 22, 2026. Four deployment models on Ubuntu 26.04.1 in VMware. Discussion scheduled for December 23 at 13:00. Course project p3 and presentation slides 6–7 define the four models. Instructor acceptance of VMware instead of VirtualBox has not been independently confirmed.
| Stage | Local URL | Revision |
|---|---|---|
| VM | http://192.168.18.130/ | 65b6633 |
| Docker | http://192.168.18.130:8080/ | 3914919 |
| Kubernetes | http://192.168.18.130:8081/ | 4b20c9c |
| Hybrid | http://192.168.18.130:8082/ | Local review |
Hybrid reuses the original VM PostgreSQL database and approved Docker image in the existing Minikube cluster, using namespace cybershield-hybrid. A TCP relay binds the Ubuntu bridge 192.168.49.1:15432 and accepts source node 192.168.49.2 only; the original database remains on loopback. A disallowed host source was rejected. This is node-level rather than namespace-level filtering.
Hybrid saved 5/5 via HTTP 201, increasing the VM count from 6 to 7; all Pods and the direct VM SQL matched. All seven rows survived application Pod replacements, and the browser then saved another 5/5, giving eight verified rows. Self-healing 3.640s and 19 HTTP 200 samples; scaling 2 to 4 in 3.678s, all four read the same database, restored two. All four HTTP endpoints ready and Stage 3 PVC Bound. Previous stages each passed 50 tests; Hybrid exercised real HTTP/SQL rather than repeating those unchanged tests.
| Metric | VM | Docker | Kubernetes | Hybrid |
|---|---|---|---|---|
| App startup | 0.233s | 3.984s | 3.028s | 3.484s |
| App idle memory | 29.48 MiB systemd | 32.81 MiB docker stats | 32.85 + 33.41 MiB working set | 51.84 + 33.34 MiB working set |
| Disk | checkout 51 MiB, PG cluster 63 MiB | app 212MB, DB 656MB, volume 62.69 MiB | PVC 1GiB requested, data 62.69 MiB | checkout 2.4MiB before docs, shared image 212MB, original DB logical 8,001,215 bytes |
| Failure behavior | Nginx 502 | connection unavailable | 3.160s, zero failures/30 | 3.640s, zero failures/19 |
| Scale effort | four additional, 1 prepared command, 0.739s | four additional, 1 command, 2.152s | four total, 1 command, 3.093s | four total, 1 command, 3.678s |
Startup scopes differ: existing VM service, existing Docker container, Kubernetes scale from zero to two, Hybrid manifests with cached images and running DB/cluster. Memory tools and scopes differ. Disk figures cannot be summed because of shared images and DB. Relay RSS 15228 and 14084 KiB; host available disk 8.2 GiB. Single observations are not a standardized benchmark. Evidence: docs/hybrid-evidence and previous stage branches. Run resume.py after boot to restore relays. Pending: Hybrid upload approval and final report (maximum eight pages according to project handover), presentation, backup video and contribution assessment.

## Recorded commands, outputs and diagrams

```mermaid
flowchart LR
 W[Windows browser] -->|8082| R[Ubuntu LAN relay]
 R -->|30101| S[Hybrid NodePort]
 S --> P[2 to 4 Flask Pods]
 P -->|192.168.49.1:15432| B[Restricted Ubuntu bridge relay]
 B -->|127.0.0.1:5432| D[(Original VM PostgreSQL)]
 V[VM Flask] --> D
```
