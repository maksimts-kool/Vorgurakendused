# VR-10 Elasticsearch ja Kibana Dockeriga

See kaust katab nüüd järgmised osad:

- `VR 10.0` Elasticsearchi paigaldus, haldus, backup ja päringud
- `VR 10.1` Kibana paigaldus, Elasticsearchiga sidumine ja GUI kasutus
- `VR 10.2` fullstack süsteemi logide tsentraliseerimine
- `VR 10.3` Kibana visualiseerimine ja dashboardide loomine

Lahendus kasutab `Docker Compose`-i, mitte Ubuntu `apt` ja `systemctl` käske.

Kõik käsud käivita kaustast `VR-10`.

## Kasutatavad teenused

- Elasticsearch: `http://localhost:9200`
- Kibana: `http://localhost:5601`

Compose failis on kasutusel järgmised teenused:

- `elasticsearch`
- `kibana_token_setup`
- `kibana`

## 1. Ettevalmistus

Loo keskkonnafail:

```bash
cp .env.example .env
```

Näidis:

```dotenv
STACK_VERSION=8.19.12
ELASTIC_PASSWORD=muuda-see-tugevaks-parooliks
ES_PORT=9200
KIBANA_PORT=5601
KIBANA_SECURITY_ENCRYPTION_KEY=replace-with-a-random-32-plus-char-string-0001
KIBANA_ENCRYPTEDSAVEDOBJECTS_ENCRYPTION_KEY=replace-with-a-random-32-plus-char-string-0002
KIBANA_REPORTING_ENCRYPTION_KEY=replace-with-a-random-32-plus-char-string-0003
```

Oluline: Kibana ja Elasticsearch peavad olema täpselt sama versiooniga. Selles lahenduses kasutavad mõlemad muutujat `STACK_VERSION`.
Need kolm Kibana võtit hoiavad ära hoiatused puuduvate encryption key'de kohta ja säilitavad seansside ning salvestatud objektide käitumise üle taaskäivituste.

## 2. Teenuste käivitamine

Käivita kogu komplekt:

```bash
docker compose up -d
```

Kontrolli teenuste olekut:

```bash
docker compose ps
docker compose logs -f elasticsearch
docker compose logs -f kibana
```

Kui kõik on valmis, peaksid mõlemad konteinerid olema `running` või `healthy`.

## 3. VR 10.0 Elasticsearch

### Paigalduse kontroll

```bash
curl -u elastic:$ELASTIC_PASSWORD http://localhost:9200
```

Kui kõik on korras, saad vastu JSON-vastuse klastri info kohta.

### Backup kaust

Snapshot'ide kaust on juba seadistatud:

- hostmasinas: `./backups`
- konteineris: `/usr/share/elasticsearch/backups`

Seadistus `path.repo=/usr/share/elasticsearch/backups` antakse Elasticsearchile Compose failist automaatselt kaasa.

### Snapshot-repositooriumi loomine

```bash
curl -u elastic:$ELASTIC_PASSWORD -X PUT \
  "http://localhost:9200/_snapshot/minu_backup_repo" \
  -H 'Content-Type: application/json' \
  -d '{
    "type": "fs",
    "settings": {
      "location": "/usr/share/elasticsearch/backups"
    }
  }'
```

### Snapshoti tegemine

```bash
curl -u elastic:$ELASTIC_PASSWORD -X PUT \
  "http://localhost:9200/_snapshot/minu_backup_repo/snapshot_1?wait_for_completion=true"
```

### Snapshoti taastamine

Kõigi indeksite taastamine:

```bash
curl -u elastic:$ELASTIC_PASSWORD -X POST \
  "http://localhost:9200/_snapshot/minu_backup_repo/snapshot_1/_restore"
```

Konkreetsete indeksite taastamine ja ümbernimetamine:

```bash
curl -u elastic:$ELASTIC_PASSWORD -X POST \
  "http://localhost:9200/_snapshot/minu_backup_repo/snapshot_1/_restore" \
  -H 'Content-Type: application/json' \
  -d '{
    "indices": "index_1,index_2",
    "rename_pattern": "index_(.+)",
    "rename_replacement": "restored_index_$1"
  }'
```

### Administreerimine

Klastri tervis:

```bash
curl -u elastic:$ELASTIC_PASSWORD \
  "http://localhost:9200/_cat/health?v"
```

Sõlmed:

```bash
curl -u elastic:$ELASTIC_PASSWORD \
  "http://localhost:9200/_cat/nodes?v"
```

Indeksid:

```bash
curl -u elastic:$ELASTIC_PASSWORD \
  "http://localhost:9200/_cat/indices?v"
```

Indeksi kustutamine:

```bash
curl -u elastic:$ELASTIC_PASSWORD -X DELETE \
  "http://localhost:9200/minu_indeks"
```

### Andmete lisamine ja päringud

Dokumendi lisamine:

```bash
curl -u elastic:$ELASTIC_PASSWORD -X PUT \
  "http://localhost:9200/tooted/_doc/1?refresh=wait_for" \
  -H 'Content-Type: application/json' \
  -d '{
    "nimi": "Nutikell",
    "hind": 199.99,
    "laos": true,
    "kategooria": "elektroonika"
  }'
```

Päring ID järgi:

```bash
curl -u elastic:$ELASTIC_PASSWORD \
  "http://localhost:9200/tooted/_doc/1"
```

Lihtne otsing:

```bash
curl -u elastic:$ELASTIC_PASSWORD \
  "http://localhost:9200/tooted/_search?q=nutikell"
```

Query DSL otsing:

```bash
curl -u elastic:$ELASTIC_PASSWORD -X POST \
  "http://localhost:9200/tooted/_search" \
  -H 'Content-Type: application/json' \
  -d '{
    "query": {
      "bool": {
        "must": [
          { "match": { "kategooria": "elektroonika" } }
        ],
        "filter": [
          { "range": { "hind": { "lt": 200 } } }
        ]
      }
    }
  }'
```

## 4. VR 10.1 Kibana

### Kibana paigaldamine Dockeriga

Kibana paigaldatakse samast `docker-compose.yml` failist. Eraldi `apt install kibana` ega `systemctl` käske ei ole vaja kasutada.

Käivitamine:

```bash
docker compose up -d kibana
```

Või koos Elasticsearchiga:

```bash
docker compose up -d
```

### Kibana ja Elasticsearchi sidumine

Elastic 8.x puhul kasutatakse Kibana ühendamiseks turvalist service account token'it. Selles Docker-lahenduses luuakse token automaatselt teenusega `kibana_token_setup` ja Kibana kasutab seda käivitumisel.

Oluline erinevus: Ubuntu/TLS juhendis kasutatakse enrollment token'it brauseri kaudu. Selles laboris töötab Elasticsearch teadlikult `http://` peal, seega on praktilisem kasutada otse Kibana service account token'it.

Token luuakse automaatselt käsuga:

```bash
docker compose up -d
```

Soovi korral saad kontrollida, et tokenifail tekkis:

```text
./tokens/kibana_service_token
```

Kui Kibana on käivitunud, on see Elasticsearchiga juba seotud ja brauseris eraldi enrollment token'i sisestamine ei ole vajalik.

### Kibana avamine brauseris

Ava:

```text
http://localhost:5601
```

Logi sisse:

- kasutaja: `elastic`
- parool: sama väärtus, mille määrasid `.env` failis muutujale `ELASTIC_PASSWORD`

### Kibana haldusvõimalused

Pärast sisselogimist saad kasutada järgmisi põhilisi vaateid:

- `Stack Management` indeksite, ILM-i ja seadistuste haldamiseks
- `Dev Tools` Elasticsearchi päringute mugavaks käivitamiseks
- `Security` kasutajate ja rollide haldamiseks
- `Discover` dokumentide ja logide sirvimiseks

### Graafiline kasutajaliides ja visualiseerimine

Kibana peamised tööriistad:

- `Discover` toorandmete otsimiseks ja filtreerimiseks
- `Visualize Library` üksikute graafikute loomiseks
- `Dashboard` mitme visualiseeringu koondamiseks ühele vaatele
- `Maps` ja `Canvas` edasijõudnud visualiseerimiseks

## 5. VR 10.2 Fullstack süsteemi logide tsentraliseerimine

Selle osa eesmärk on koondada veebiserveri, andmebaasi ja rakenduse API logid Elasticsearchi, et neid saaks hiljem Kibanast ühe tervikuna vaadata.

### 5.1 Rollid ja arhitektuur

Praktikumi rühmatöö loogika võib olla järgmine:

- `CEO / Tiimijuht`: koondab lõpptulemuse ja ehitab viimase dashboardi
- `DB Admin`: saadab andmebaasi logid indeksisse `db-logs`
- `Webserver Admin`: saadab veebiserveri logid indeksisse `server-logs`
- `App Admin / Developer`: genereerib API logid indeksisse `api-logs`

Selles repo lahenduses võib sama inimene teha kõik rollid järjest läbi.

### 5.2 Soovituslik logiformaat

Tsentraliseeritud logimise puhul on kõige tähtsam, et logikirjed oleksid struktureeritud JSON kujul.

Soovituslik minimaalne väljade komplekt:

```json
{
  "@timestamp": "2026-04-20T09:00:00Z",
  "timestamp": "2026-04-20T09:00:00Z",
  "component": "API",
  "level": "ERROR",
  "message": "Andmebaasi ühendus ebaõnnestus"
}
```

Kasulikud lisaväljad, kui need on olemas:

- `client_ip`
- `path`
- `method`
- `status_code`
- `service.name`
- `host.name`

### 5.3 Näidisskriptid selles kaustas

Selles kaustas on nüüd olemas kaks abivahendit:

- [scripts/send-single-log.sh](/Users/maksim/Documents/Vorgurakendused/VR-10/scripts/send-single-log.sh): saadab ühe logikirje otse Elasticsearchi
- [scripts/import-jsonl-logs.py](/Users/maksim/Documents/Vorgurakendused/VR-10/scripts/import-jsonl-logs.py): loeb JSONL logifaili ja saadab kõik kirjed indeksisse

Lisaks on kaasas näidisandmed:

- [sample-logs/server-logs.jsonl](/Users/maksim/Documents/Vorgurakendused/VR-10/sample-logs/server-logs.jsonl)
- [sample-logs/db-logs.jsonl](/Users/maksim/Documents/Vorgurakendused/VR-10/sample-logs/db-logs.jsonl)
- [sample-logs/api-logs.jsonl](/Users/maksim/Documents/Vorgurakendused/VR-10/sample-logs/api-logs.jsonl)

### 5.4 Elasticsearchi käivitamine ja logide saatmine

Käivita teenused:

```bash
docker compose up -d
export ELASTIC_PASSWORD='muuda-see-tugevaks-parooliks'
```

Saada üks näidislogi bashi skriptiga:

```bash
bash scripts/send-single-log.sh server-logs webserver INFO "Apache server käivitus edukalt"
bash scripts/send-single-log.sh db-logs database ERROR "Andmebaasi ühenduse viga: timeout"
bash scripts/send-single-log.sh api-logs API INFO "GET /api/products tagastas 200"
```

Saada terve logifail Pythoni skriptiga:

```bash
python3 scripts/import-jsonl-logs.py --index server-logs --file sample-logs/server-logs.jsonl
python3 scripts/import-jsonl-logs.py --index db-logs --file sample-logs/db-logs.jsonl
python3 scripts/import-jsonl-logs.py --index api-logs --file sample-logs/api-logs.jsonl
```

Kõik kolm indeksit kontrollimiseks:

```bash
curl -u elastic:$ELASTIC_PASSWORD "http://localhost:9200/_cat/indices?v"
```

### 5.5 Reaalsete logide sidumine

Kui sul on olemas päris logifailid, kasuta sama Pythoni skripti nende saatmiseks.

Näide veebiserveri logide jaoks:

```bash
python3 scripts/import-jsonl-logs.py \
  --index server-logs \
  --file /path/to/server-log.jsonl \
  --component webserver
```

Näide andmebaasi logide jaoks:

```bash
python3 scripts/import-jsonl-logs.py \
  --index db-logs \
  --file /path/to/db-log.jsonl \
  --component database
```

Näide API logide jaoks:

```bash
python3 scripts/import-jsonl-logs.py \
  --index api-logs \
  --file /path/to/api-log.jsonl \
  --component api
```

Kui sinu rakendus ei saada logisid otse Elasticsearchi, siis lase API-l kirjutada JSONL faili ja impordi see sama kogujaga.

### 5.6 API logide genereerimine

Rakenduse logid peaksid sisaldama vähemalt:

- sündmuse aega
- taset `INFO`, `WARN` või `ERROR`
- tegevuse kirjeldust

Soovituslikud API sündmused logimiseks:

- sissetulev päring
- edukas andmete loomine või muutmine
- valideerimisviga
- andmebaasi ühenduse või päringu viga

Näidis JSON-logi:

```json
{
  "@timestamp": "2026-04-20T09:15:00Z",
  "timestamp": "2026-04-20T09:15:00Z",
  "component": "API",
  "level": "INFO",
  "message": "POST /api/orders lõpetati edukalt",
  "method": "POST",
  "path": "/api/orders",
  "status_code": 201
}
```

### 5.7 Kibana konsolideeritud vaade

Kui logid on Elasticsearchi saadetud, loo Kibanas `Data View` mustriga:

- `*-logs`

See haarab korraga:

- `server-logs`
- `db-logs`
- `api-logs`

Oluline: Kibanas sisesta muster lihtsalt kujul `*-logs`. Kui kasutad sama mustrit terminalis, siis `zsh` proovib tärni globina lahti pakkida. Terminalikäskudes hoia see alati jutumärkides, näiteks:

```bash
curl -u elastic:$ELASTIC_PASSWORD "http://localhost:9200/*-logs/_search?pretty&size=5"
curl -u elastic:$ELASTIC_PASSWORD "http://localhost:9200/_cat/indices/*-logs?v"
```

Kui saad vastuseks tühjad tulemused või ainult `_cat/indices` päise, siis wildcard töötab, aga Elasticsearchis ei ole veel ühtegi indeksit, mis vastaks mustrile `*-logs`. Sellisel juhul impordi esmalt logid indeksitesse nagu `server-logs`, `db-logs` ja `api-logs`.

Soovituslik tsentraalne dashboard võiks sisaldada vähemalt:

- viimased andmebaasi veateated tabelina
- API päringute maht ajas `Line` või `Bar` diagrammina
- veebiserveri sündmuste üldstatistika `Metric`, `Pie` või tabelina

### 5.8 Tõrkeotsing

Kui logisid ei jõua Elasticsearchi:

- kontrolli, et `docker compose ps` näitab `elasticsearch` ja `kibana` töötavana
- kontrolli, et `ELASTIC_PASSWORD` on shellis määratud
- kontrolli, et logikirjetel oleks olemas `@timestamp` või vähemalt `timestamp`
- kontrolli, et indeksinimed oleksid õiged, näiteks `server-logs`, `db-logs`, `api-logs`

Näidisotsingud:

```bash
curl -u elastic:$ELASTIC_PASSWORD "http://localhost:9200/server-logs/_search?pretty&size=3"
curl -u elastic:$ELASTIC_PASSWORD "http://localhost:9200/db-logs/_search?pretty&size=3"
curl -u elastic:$ELASTIC_PASSWORD "http://localhost:9200/api-logs/_search?pretty&size=3"
```

## 6. VR 10.3 Kibana visualiseerimine ja dashboardid

See osa eeldab, et:

- Elasticsearch töötab
- Kibana töötab
- Elasticsearchis on olemas logiindeksid nagu `server-logs` ja `db-logs`
- logid sisaldavad ajavälja, tavaliselt `@timestamp` või `timestamp`

Kui sa ei ole veel logisid sisse toonud, siis loo need esmalt eelmiste praktikute käigus või impordi oma logid enne dashboardi ehitamist.

### 6.1 Data View loomine veebiserveri logidele

1. Ava Kibana aadressil `http://localhost:5601`.
2. Mine `Stack Management -> Data Views`.
3. Vajuta `Create data view`.
4. Sisesta nimeks või mustriks:
   - `server-logs`, kui indeks on täpselt selle nimega
   - või `server-*`, kui kasutad mitut sarnast indeksit
5. Vali `Timestamp field` rippmenüüst logide ajaväli:
   - tavaliselt `@timestamp`
   - mõnikord `timestamp`
6. Salvesta Data View.

Kui ajavälja ei vali, siis ei saa Kibana ajateljega visualiseeringuid korrektselt kuvada.

Elasticu ametlik juhend:

https://www.elastic.co/guide/en/kibana/current/data-views.html

### 6.2 Discover vaates andmete kontrollimine

1. Ava vasakult menüüst `Discover`.
2. Vali loodud Data View `server-logs`.
3. Määra ülevalt paremalt piisav ajavahemik, näiteks:
   - `Last 24 hours`
   - `Last 7 days`
4. Kontrolli, et logiread on nähtavad.

Näidisotsingud Discoveris:

- `level : "ERROR"`
- `log.level : "ERROR"`
- `status >= 500`
- `client_ip : *`

Kui sa ei tea täpset väljanime, ava mõni logirida ja kontrolli vasakult väljade loendist, millise nime all tase, sõnum ja IP aadress sinu indeksis olemas on.

Elasticu Discover juhend:

https://www.elastic.co/guide/en/kibana/current/discover.html

### 6.3 Veebiserveri dashboardi loomine

Loo menüüst `Dashboard -> Create new dashboard` uus töölaud, näiteks nimega `Veebiserveri monitooring`.

Soovituslikud paneelid:

#### 1. Logide detailvaade

Lisa dashboardile logide tabel kas:

- salvestatud Discover otsinguna
- või `Lens` / `Data Table` visualiseeringuna

Kasulikud veerud:

- `@timestamp`
- `message`
- `level` või `log.level`
- `client_ip`

#### 2. Logitasemete osakaal

Loo `Lens` visualiseering tüübiga `Pie` või `Donut`.

- andmeallikas: `server-logs`
- metric: `Count of records`
- slice by: `level` või `log.level`

Tulemus näitab, kui suur osa logidest on `INFO`, `WARN`, `ERROR` ja muud tasemed.

#### 3. Üldine aktiivsus

Loo `Lens` visualiseering tüübiga `Metric`.

- väärtus: `Count of records`

See näitab valitud ajavahemiku jooksul kõigi logikirjete koguarvu.

#### 4. Kliendi IP-aadresside edetabel

Loo `Lens` visualiseering tüübiga `Bar chart` või `Table`.

- metric: `Count of records`
- group by: `client_ip`, `source.ip` või muu sinu logides olev IP väli
- sort: kahanevalt `Count`
- kuva näiteks `Top 5` või `Top 10`

See aitab kiiresti leida kõige aktiivsemad kliendid või võimaliku ründeliikluse.

Elasticu dashboardide juhend:

https://www.elastic.co/guide/en/kibana/current/dashboard.html

Elasticu Lens juhend:

https://www.elastic.co/guide/en/kibana/current/lens.html

### 6.4 Andmebaasi logide lisamine

Korda sama protsessi andmebaasi indeksile:

1. `Stack Management -> Data Views`
2. `Create data view`
3. mustriks `db-logs` või `db-*`
4. vali `@timestamp` või `timestamp`
5. salvesta

Seejärel lisa olemasolevale dashboardile andmebaasi paneelid.

Soovituslikud paneelid:

#### 1. Andmebaasi sündmuste jaotus

Loo `Pie` või `Donut` visualiseering.

- andmeallikas: `db-logs`
- metric: `Count of records`
- slice by: sündmuse väli, näiteks `event`, `level`, `status` või `message.keyword`

Kui logistruktuur on lihtne, siis võib sobida ka `level` järgi jaotus, näiteks `INFO`, `WARN`, `ERROR`.

#### 2. Andmebaasi vealogide tabel

Loo väike tabel või salvesta Discover otsing, mis kuvab ainult vead.

Näidisfiltrid:

- `level : "ERROR"`
- `log.level : "ERROR"`
- `message : "*timeout*"`
- `message : "*connection failed*"`

Kasulikud väljad tabelis:

- `@timestamp`
- `message`
- `level`
- `host.name`
- `service.name`

### 6.5 Valmis töö tulemus

Praktikumi lõpus peaks sul olema vähemalt üks salvestatud dashboard, mis näitab:

- veebiserveri logide detailvaadet
- logitasemete jaotust
- logide koguarvu
- kõige aktiivsemaid IP-aadresse
- andmebaasi sündmuste jaotust
- andmebaasi vealogide tabelit

Soovituslik nimi:

- `Veebiserveri monitooring`
- või laiendatud kujul `Fullstack logide monitooring`

### 6.6 Tõrkeotsing

Kui dashboard ei näita andmeid, kontrolli järgmisi asju:

- õige `Data View` on valitud
- ajavahemik on piisavalt lai
- logides on olemas `@timestamp` või muu ajaväli
- kasutatud välja nimi on õige, näiteks `level` vs `log.level`
- väli on agregeeritav, kui kasutad tabelit, pie charti või bar charti

Indeksite kontrollimiseks saad kasutada:

```bash
curl -u elastic:$ELASTIC_PASSWORD "http://localhost:9200/_cat/indices?v"
```

Dokumentide näidisotsing:

```bash
curl -u elastic:$ELASTIC_PASSWORD "http://localhost:9200/server-logs/_search?pretty&size=3"
curl -u elastic:$ELASTIC_PASSWORD "http://localhost:9200/db-logs/_search?pretty&size=3"
```

Väljade kontroll mappings kaudu:

```bash
curl -u elastic:$ELASTIC_PASSWORD "http://localhost:9200/server-logs/_mapping?pretty"
curl -u elastic:$ELASTIC_PASSWORD "http://localhost:9200/db-logs/_mapping?pretty"
```

## 7. VR 10.4 Logs Forward API

Selle osa eesmärk on saata logisid kursuse välisesse keskserverisse, mitte oma lokaalsesse Elasticsearchi.

Vaikimisi kasutavad allolevad skriptid neid väärtusi:

- Base URL: `https://srv1073565.hstgr.cloud:8443/api/v1`
- `x-api-id: public`
- `x-api-key: public`

Mõlemad skriptid jätavad TLS sertifikaadi kontrolli vaikimisi välja, sest juhendis kasutatakse samuti `curl -k`. Kui serveri sertifikaat on korras ja tahad kontrolli sisse lülitada, lisa lipp `--verify-tls`.

### 7.1 Healthcheck

Skript:

- [scripts/check-forward-api-health.py](/Users/maksim/Documents/Vorgurakendused/VR-10/scripts/check-forward-api-health.py)

Käivitus:

```bash
python3 scripts/check-forward-api-health.py
```

Kui soovid kasutada teisi võtmeid:

```bash
python3 scripts/check-forward-api-health.py \
  --api-id minu_id \
  --api-key minu_voti
```

Eduka kontrolli korral peaks vastuses olema:

```json
{
  "status": "ok",
  "elasticsearch": "connected"
}
```

### 7.2 Nimelise logi saatmine

Skript:

- [scripts/send-forward-api-log.py](/Users/maksim/Documents/Vorgurakendused/VR-10/scripts/send-forward-api-log.py)

Kõige mugavam viis oma nimega logi saata:

```bash
python3 scripts/send-forward-api-log.py \
  --name "Mari Maasikas" \
  --service "MMaasikaTest"
```

See loob sõnumi kujul `Tere, siin Mari Maasikas`.

Kui soovid sõnumit ise määrata:

```bash
python3 scripts/send-forward-api-log.py \
  --message "Tere, siin Mari Maasikas" \
  --service "MMaasikaTest" \
  --level "DEBUG" \
  --metadata '{"course":"VR-10.4"}'
```

Skript saadab JSON-kujul payload'i:

```json
{
  "level": "INFO",
  "message": "Tere, siin Mari Maasikas",
  "service": "MMaasikaTest",
  "timestamp": "2026-04-20T09:15:00Z",
  "metadata": {}
}
```

### 7.3 Tõrkeotsing

Kui server tagastab `502 Bad Gateway`, siis probleem on tõenäoliselt keskserveri poolel ja sama viga näed ka `curl` käsuga. Sellisel juhul on skriptid endiselt korras, kuid päring tuleb hiljem uuesti proovida.

## 8. Kasulikud käsud

Teenuste peatamine:

```bash
docker compose stop
```

Teenuste taaskäivitus:

```bash
docker compose restart
```

Konteinerite eemaldamine:

```bash
docker compose down
```

Koos volume'itega eemaldamine:

```bash
docker compose down -v
```

## 9. Kiire test

```bash
cp .env.example .env
docker compose up -d
export ELASTIC_PASSWORD='muuda-see-tugevaks-parooliks'
curl -u elastic:$ELASTIC_PASSWORD http://localhost:9200
bash scripts/send-single-log.sh server-logs webserver INFO "Apache server käivitus edukalt"
python3 scripts/import-jsonl-logs.py --index api-logs --file sample-logs/api-logs.jsonl
curl -u elastic:$ELASTIC_PASSWORD -X PUT "http://localhost:9200/tooted/_doc/1?refresh=wait_for" -H 'Content-Type: application/json' -d '{"nimi":"Nutikell","hind":199.99,"laos":true,"kategooria":"elektroonika"}'
curl -u elastic:$ELASTIC_PASSWORD "http://localhost:9200/tooted/_search?q=nutikell"
curl -u elastic:$ELASTIC_PASSWORD -X PUT "http://localhost:9200/_snapshot/minu_backup_repo" -H 'Content-Type: application/json' -d '{"type":"fs","settings":{"location":"/usr/share/elasticsearch/backups"}}'
curl -u elastic:$ELASTIC_PASSWORD -X PUT "http://localhost:9200/_snapshot/minu_backup_repo/snapshot_1?wait_for_completion=true"
open http://localhost:5601
```

## 10. Iseseisev õppematerjal

Ametlik Elasticu juhend Kibana dashboardide jaoks:

https://www.elastic.co/guide/en/kibana/current/tutorial-build-dashboard.html

Elasticu tasuta õppematerjalid:

https://www.elastic.co/training/free

## 11. Mis on siin teistmoodi kui Ubuntu juhendis

- `apt` ja `systemctl` asemel kasutatakse `docker compose` käske
- Kibana ja Elasticsearch käivituvad samast Compose failist
- logide tsentraliseerimiseks on kaasas näidisskriptid ja näidislogid
- versioonihaldus käib ühe muutujaga `STACK_VERSION`
- Dockeri Kibana vaikimisi kuulab juba aadressil `0.0.0.0`
- selles lahenduses kasutatakse Dockeri jaoks automaatselt loodud Kibana service account token'it
