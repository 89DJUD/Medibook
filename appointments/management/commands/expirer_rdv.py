"""
Commande de gestion : expirer_rdv
----------------------------------
Marque automatiquement comme 'absent' les rendez-vous dont la date
est dépassée et dont le statut est encore 'attente' ou 'confirme'.

Usage :
    python manage.py expirer_rdv
    python manage.py expirer_rdv --dry-run   # aperçu sans modification
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import date

from appointments.models import RendezVous
from notifications.utils import creer_notification


class Command(BaseCommand):
    help = "Expire les rendez-vous passés (attente/confirme → absent)"

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help="Affiche les RDV concernés sans les modifier",
        )

    def handle(self, *args, **options):
        aujourd_hui = date.today()
        dry_run = options['dry_run']

        # RDV dont la date est strictement passée et statut non-terminal
        rdv_expires = RendezVous.objects.filter(
            date__lt=aujourd_hui,
            statut__in=[RendezVous.STATUT_ATTENTE, RendezVous.STATUT_CONFIRME],
        ).select_related('patient', 'medecin')

        total = rdv_expires.count()

        if total == 0:
            self.stdout.write(self.style.SUCCESS("OK Aucun rendez-vous a expirer."))
            return

        if dry_run:
            self.stdout.write(
                self.style.WARNING(f"[DRY-RUN] {total} rendez-vous seraient marques 'absent' :")
            )
            for rdv in rdv_expires:
                self.stdout.write(
                    f"  RDV #{rdv.pk} - {rdv.patient.get_full_name()} "
                    f"avec {rdv.medecin} le {rdv.date} ({rdv.statut})"
                )
            return

        # Mise à jour en base + notifications
        count = 0
        for rdv in rdv_expires:
            rdv.statut = RendezVous.STATUT_ABSENT
            rdv.save(update_fields=['statut'])

            # Notifier le patient
            creer_notification(
                rdv.patient,
                "Rendez-vous expire",
                f"Votre RDV avec {rdv.medecin} du {rdv.date} a {rdv.heure} "
                f"a ete marque comme non-honore.",
                'alerte',
            )
            count += 1

        self.stdout.write(
            self.style.SUCCESS(f"OK {count} rendez-vous marques comme 'absent'.")
        )
