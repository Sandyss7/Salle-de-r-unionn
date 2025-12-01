import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
import json
import os
from typing import List, Dict, Optional

# ============================================================================
# CONFIGURATION EMAIL - À MODIFIER AVEC VOS IDENTIFIANTS
# ============================================================================

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SENDER_EMAIL = "votre.email@gmail.com"  # Remplacer avec votre email
SENDER_PASSWORD = "votre_mot_de_passe_app"  # Remplacer avec mot de passe d'application

# ============================================================================
# BASE DE DONNÉES DES RÉSERVATIONS
# ============================================================================

RESERVATIONS_FILE = "reservations.json"

class SalleReunion:
    """Gère les réservations de la salle de réunion unique"""
    
    def __init__(self):
        self.nom_salle = "Salle de Réunion"
        self.reservations = self.charger_reservations()
    
    def charger_reservations(self) -> List[Dict]:
        """Charge les réservations depuis le fichier JSON"""
        if os.path.exists(RESERVATIONS_FILE):
            try:
                with open(RESERVATIONS_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return []
        return []
    
    def sauvegarder_reservations(self):
        """Sauvegarde les réservations dans le fichier JSON"""
        with open(RESERVATIONS_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.reservations, f, ensure_ascii=False, indent=2)
    
    def verifier_disponibilite(self, date: str, heure_debut: str, heure_fin: str) -> bool:
        """
        Vérifie si la salle est disponible pour la période demandée
        Format date: YYYY-MM-DD, Format heure: HH:MM
        """
        for reservation in self.reservations:
            if reservation['date'] == date:
                # Convertir les heures en minutes pour comparaison facile
                debut_demande = int(heure_debut.split(':')[0]) * 60 + int(heure_debut.split(':')[1])
                fin_demande = int(heure_fin.split(':')[0]) * 60 + int(heure_fin.split(':')[1])
                
                debut_existant = int(reservation['heure_debut'].split(':')[0]) * 60 + int(reservation['heure_debut'].split(':')[1])
                fin_existante = int(reservation['heure_fin'].split(':')[0]) * 60 + int(reservation['heure_fin'].split(':')[1])
                
                # Vérifier les chevauchements
                if not (fin_demande <= debut_existant or debut_demande >= fin_existante):
                    return False
        
        return True
    
    def reserver(self, nom_personne: str, email: str, date: str, heure_debut: str, 
                 heure_fin: str, sujet: str, nombre_personnes: int) -> tuple[bool, str]:
        """Crée une nouvelle réservation"""
        
        # Validation de la date (pas dans le passé)
        try:
            date_obj = datetime.strptime(date, "%Y-%m-%d")
            if date_obj.date() < datetime.now().date():
                return False, "❌ Erreur: La date ne peut pas être dans le passé"
        except ValueError:
            return False, "❌ Erreur: Format de date invalide (YYYY-MM-DD)"
        
        # Validation des heures
        try:
            datetime.strptime(heure_debut, "%H:%M")
            datetime.strptime(heure_fin, "%H:%M")
            
            if heure_debut >= heure_fin:
                return False, "❌ Erreur: L'heure de début doit être avant l'heure de fin"
        except ValueError:
            return False, "❌ Erreur: Format d'heure invalide (HH:MM)"
        
        # Vérifier la disponibilité
        if not self.verifier_disponibilite(date, heure_debut, heure_fin):
            return False, f"❌ Erreur: La salle n'est pas disponible à cette date et heure"
        
        # Créer la réservation
        reservation = {
            'id': len(self.reservations) + 1,
            'nom_personne': nom_personne,
            'email': email,
            'date': date,
            'heure_debut': heure_debut,
            'heure_fin': heure_fin,
            'sujet': sujet,
            'nombre_personnes': nombre_personnes,
            'date_reservation': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        self.reservations.append(reservation)
        self.sauvegarder_reservations()
        
        # Envoyer l'email de confirmation
        succes_email, message_email = self.envoyer_confirmation(reservation)
        
        if succes_email:
            return True, f"✅ Réservation confirmée! Un email de confirmation a été envoyé à {email}"
        else:
            return True, f"✅ Réservation créée, mais l'email n'a pas pu être envoyé. ({message_email})"
    
    def envoyer_confirmation(self, reservation: Dict) -> tuple[bool, str]:
        """Envoie un email de confirmation de réservation"""
        try:
            # Créer le message
            message = MIMEMultipart('alternative')
            message['Subject'] = f"Confirmation de réservation - {self.nom_salle}"
            message['From'] = SENDER_EMAIL
            message['To'] = reservation['email']
            
            # Texte brut
            texte_brut = f"""
Bonjour {reservation['nom_personne']},

Votre réservation a été confirmée!

Détails de la réservation:
- Salle: {self.nom_salle}
- Date: {reservation['date']}
- Heure: {reservation['heure_debut']} à {reservation['heure_fin']}
- Sujet: {reservation['sujet']}
- Nombre de participants: {reservation['nombre_personnes']}
- Numéro de réservation: {reservation['id']}

Cordialement,
Système de Gestion des Salles
"""
            
            # HTML formaté (plus élégant)
            html = f"""
            <html>
              <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                  <div style="background-color: #4CAF50; color: white; padding: 20px; border-radius: 5px; text-align: center;">
                    <h1 style="margin: 0;">✓ Réservation Confirmée</h1>
                  </div>
                  
                  <div style="background-color: #f9f9f9; padding: 20px; margin-top: 20px; border-radius: 5px;">
                    <p>Bonjour <strong>{reservation['nom_personne']}</strong>,</p>
                    
                    <p>Votre réservation de salle a été <strong>confirmée avec succès</strong>.</p>
                    
                    <h3 style="color: #4CAF50; border-bottom: 2px solid #4CAF50; padding-bottom: 10px;">Détails de votre réservation:</h3>
                    
                    <table style="width: 100%; border-collapse: collapse;">
                      <tr style="background-color: #f0f0f0;">
                        <td style="padding: 10px; font-weight: bold;">Salle:</td>
                        <td style="padding: 10px;">{self.nom_salle}</td>
                      </tr>
                      <tr>
                        <td style="padding: 10px; font-weight: bold;">Date:</td>
                        <td style="padding: 10px;">{reservation['date']}</td>
                      </tr>
                      <tr style="background-color: #f0f0f0;">
                        <td style="padding: 10px; font-weight: bold;">Heure:</td>
                        <td style="padding: 10px;">{reservation['heure_debut']} à {reservation['heure_fin']}</td>
                      </tr>
                      <tr>
                        <td style="padding: 10px; font-weight: bold;">Sujet:</td>
                        <td style="padding: 10px;">{reservation['sujet']}</td>
                      </tr>
                      <tr style="background-color: #f0f0f0;">
                        <td style="padding: 10px; font-weight: bold;">Participants:</td>
                        <td style="padding: 10px;">{reservation['nombre_personnes']}</td>
                      </tr>
                      <tr>
                        <td style="padding: 10px; font-weight: bold;">Numéro de réservation:</td>
                        <td style="padding: 10px;"><strong>#{reservation['id']}</strong></td>
                      </tr>
                    </table>
                    
                    <p style="margin-top: 20px; font-size: 14px; color: #666;">
                      Merci d'arriver quelques minutes en avance. Si vous souhaitez annuler ou modifier votre réservation, 
                      veuillez contacter l'administrateur au moins 24 heures à l'avance.
                    </p>
                  </div>
                  
                  <div style="text-align: center; margin-top: 20px; font-size: 12px; color: #999;">
                    <p>Système de Gestion des Réservations - {datetime.now().strftime('%Y')}</p>
                  </div>
                </div>
              </body>
            </html>
            """
            
            # Ajouter les deux versions
            partie_texte = MIMEText(texte_brut, 'plain', 'utf-8')
            partie_html = MIMEText(html, 'html', 'utf-8')
            message.attach(partie_texte)
            message.attach(partie_html)
            
            # Envoyer l'email
            with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
                server.starttls()
                server.login(SENDER_EMAIL, SENDER_PASSWORD)
                server.send_message(message)
            
            return True, "Email envoyé avec succès"
        
        except Exception as e:
            return False, str(e)
    
    def voir_reservations(self, date: Optional[str] = None) -> str:
        """Affiche les réservations avec un beau formatage"""
        
        if not self.reservations:
            return "\n📭 Aucune réservation pour le moment\n"
        
        # Filtrer par date si spécifiée
        reservations_affichees = self.reservations
        if date:
            reservations_affichees = [r for r in self.reservations if r['date'] == date]
        
        if not reservations_affichees:
            return f"\n📭 Aucune réservation pour la date {date}\n"
        
        # Trier par date et heure
        reservations_affichees = sorted(reservations_affichees, 
                                       key=lambda x: (x['date'], x['heure_debut']))
        
        affichage = "\n" + "="*80 + "\n"
        affichage += f"{'📅 RÉSERVATIONS DE LA SALLE DE RÉUNION':^80}\n"
        affichage += "="*80 + "\n\n"
        
        for i, res in enumerate(reservations_affichees, 1):
            affichage += f"Réservation #{res['id']}\n"
            affichage += f"{'─'*80}\n"
            affichage += f"👤 Nom:              {res['nom_personne']}\n"
            affichage += f"📧 Email:            {res['email']}\n"
            affichage += f"📅 Date:             {res['date']}\n"
            affichage += f"🕐 Heure:            {res['heure_debut']} → {res['heure_fin']}\n"
            affichage += f"📝 Sujet:            {res['sujet']}\n"
            affichage += f"👥 Participants:     {res['nombre_personnes']}\n"
            affichage += f"⏰ Réservée le:      {res['date_reservation']}\n"
            affichage += "\n"
        
        affichage += "="*80 + "\n"
        return affichage
    
    def afficher_menu(self):
        """Affiche le menu principal"""
        print("\n" + "="*80)
        print(f"{'🏢 SYSTÈME DE RÉSERVATION - SALLE DE RÉUNION':^80}")
        print("="*80)
        print("\n1. 📅 Faire une réservation")
        print("2. 📋 Voir toutes les réservations")
        print("3. 🔍 Voir les réservations d'une date spécifique")
        print("4. ❌ Quitter")
        print("\n" + "="*80)


def main():
    """Fonction principale"""
    salle = SalleReunion()
    
    while True:
        salle.afficher_menu()
        choix = input("\nChoisissez une option (1-4): ").strip()
        
        if choix == '1':
            # Nouvelle réservation
            print("\n" + "─"*80)
            print("📝 NOUVELLE RÉSERVATION")
            print("─"*80)
            
            nom = input("Nom de la personne: ").strip()
            email = input("Email: ").strip()
            date = input("Date (YYYY-MM-DD): ").strip()
            heure_debut = input("Heure de début (HH:MM): ").strip()
            heure_fin = input("Heure de fin (HH:MM): ").strip()
            sujet = input("Sujet de la réunion: ").strip()
            
            try:
                nombre_personnes = int(input("Nombre de participants: ").strip())
            except ValueError:
                print("❌ Erreur: Veuillez entrer un nombre valide")
                continue
            
            succes, message = salle.reserver(nom, email, date, heure_debut, 
                                            heure_fin, sujet, nombre_personnes)
            
            print(f"\n{message}\n")
        
        elif choix == '2':
            # Voir toutes les réservations
            print(salle.voir_reservations())
        
        elif choix == '3':
            # Voir les réservations d'une date
            date_recherche = input("\nEntrez la date (YYYY-MM-DD): ").strip()
            print(salle.voir_reservations(date_recherche))
        
        elif choix == '4':
            print("\n👋 Au revoir!\n")
            break
        
        else:
            print("\n❌ Option invalide. Veuillez choisir 1, 2, 3 ou 4.\n")


if __name__ == "__main__":
    main()
