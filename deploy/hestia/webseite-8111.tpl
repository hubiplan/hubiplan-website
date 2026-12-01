#=========================================================================#
# Vereinswebseite hinter HestiaCP (nginx-Proxy-Vorlage, HTTP)             #
# Kopieren nach /usr/local/hestia/data/templates/web/nginx/               #
# Leitet nur auf HTTPS um; Let's-Encrypt-Prüfung läuft über nginx.conf_*. #
#                                                                         #
# Aufgebaut nach den Standardvorlagen von HestiaCP 1.9.4                  #
# (nginx-Vorlagen, github.com/hestiacp/hestiacp, Commit aae8b2b),         #
# GPL-3.0; von Ralf Philipsen geändert für die Vereinswebseite ab        #
# Oktober 2026, letzte Änderung 2026-12-01 (bei jeder Änderung anpassen,  #
# GPL § 5a). Diese Datei steht daher unter der GPL-3.0; Volltext in       #
# LICENSE-GPL-3.0.txt daneben, Einordnung in docs/lizenzen.md.            #
#=========================================================================#

server {
	listen      %ip%:%proxy_port%;
	server_name %domain_idn% %alias_idn%;
	error_log   /var/log/%web_system%/domains/%domain%.error.log error;

	# Kein nginx.forcessl.conf hier: Dessen Umleitung auf Server-Ebene liefe vor
	# „access_log off“ und schriebe den Vorschau-Schlüssel ins Protokoll. Die Blöcke unten
	# leiten ohnehin alles auf HTTPS um (Sicherheitsprüfung 01.12.2026, WEB-M2).

	location ~ /\.(?!well-known\/|file) {
		deny all;
		return 404;
	}

	# Vorschau-Link mit Schlüssel in der Adresse nicht protokollieren (WEB-M04)
	location ~ ^/vorschau/?$ {
		access_log off;
		return 301 https://%domain_idn%$request_uri;
	}

	location / {
		return 301 https://%domain_idn%$request_uri;
	}

	include %home%/%user%/conf/web/%domain%/nginx.conf_*;
}
