import datetime
from decimal import Decimal

# Importazioni da SQLAlchemy
from sqlalchemy import create_engine, Column, Integer, String, Enum, \
                       DECIMAL, TEXT, DATETIME, DATE, ForeignKey, \
                       UniqueConstraint, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.sql import func
import mysql.connector

# 1. CONFIGURAZIONE CONNESSIONE E DATABASE
USER="domenico"
PASSWORD="1234"
HOST="127.0.0.1"
PORT=3308
DB_NAME="sistema_prenotazioni"

# Connessione
DATABASE_URI = f"mysql+mysqlconnector://{USER}:{PASSWORD}@{HOST}:{PORT}/{DB_NAME}"
try:
    db_conn = mysql.connector.connect(user=USER, password=PASSWORD, host=HOST, port=PORT)
    cursor = db_conn.cursor() 
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}") 
    print(f"Database '{DB_NAME}' assicurato.")
    cursor.close() 
    db_conn.close() 
except mysql.connector.Error as err:
    print(f"Errore durante la creazione del database: {err}")
    exit(1)


engine = create_engine(DATABASE_URI, echo=False)

Base = declarative_base()


# 2. DEFINIZIONE DELLE CLASSI MAPPARE (MODELLI ORM)

class CLIENTE(Base):
    __tablename__ = 'CLIENTE' 
    
    # Definizione Colonne
    ID_Cliente = Column(Integer, primary_key=True, autoincrement=True)
    Nome = Column(String(100), nullable=False)
    Cognome = Column(String(100), nullable=False, index=True)
    NumeroTelefono = Column(String(20), unique=True)
    
    # Relazioni (Associazioni)
    # Un cliente può avere N prenotazioni
    prenotazioni = relationship("PRENOTAZIONE", 
                                back_populates="cliente", 
                                cascade="all, delete-orphan")

class RISORSA(Base):
    __tablename__ = 'RISORSA'
    
    ID_Risorsa = Column(Integer, primary_key=True, autoincrement=True)
    NomeRisorsa = Column(String(150), nullable=False, index=True)
    TipoRisorsa = Column(Enum('Postazione', 'Attrezzatura'), nullable=False, index=True)
    Descrizione = Column(TEXT)
    
    # Relazione 1:1 con POSTAZIONE (come da PDF pag. 79)
    postazione = relationship("POSTAZIONE", 
                              back_populates="risorsa", 
                              uselist=False, 
                              cascade="all, delete-orphan")
    
    # Relazione 1:1 con ATTREZZATURA
    attrezzatura = relationship("ATTREZZATURA", 
                                back_populates="risorsa", 
                                uselist=False, 
                                cascade="all, delete-orphan")
    
    # Relazione 1:N con DETTAGLIO_PRENOTAZIONE
    dettagli_prenotazione = relationship("DETTAGLIO_PRENOTAZIONE", 
                                         back_populates="risorsa")
    
    # Relazione 1:N con TARIFFA
    tariffe = relationship("TARIFFA", back_populates="risorsa")

class FASCIA_ORARIA(Base):
    __tablename__ = 'FASCIA_ORARIA'
    
    ID_FasciaOraria = Column(Integer, primary_key=True, autoincrement=True)
    Codice = Column(String(10), unique=True, nullable=False)
    Descrizione = Column(String(255))
    
    # Relazioni
    dettagli_prenotazione = relationship("DETTAGLIO_PRENOTAZIONE", 
                                         back_populates="fascia_oraria")
    tariffe_risorsa = relationship("TARIFFA", back_populates="fascia_oraria")
    tariffe_servizio = relationship("TARIFFA_SERVIZIO", back_populates="fascia_oraria")

class SERVIZIO_AGGIUNTIVO(Base):
    __tablename__ = 'SERVIZIO_AGGIUNTIVO'
    
    ID_Servizio = Column(Integer, primary_key=True, autoincrement=True)
    NomeServizio = Column(String(150), nullable=False, index=True)
    Descrizione = Column(TEXT)
    
    # Relazioni
    prenotazioni_servizi = relationship("PRENOTAZIONE_SERVIZIO", 
                                        back_populates="servizio",
                                        cascade="all, delete-orphan")
    tariffe_servizio = relationship("TARIFFA_SERVIZIO", back_populates="servizio")

class POSTAZIONE(Base):
    __tablename__ = 'POSTAZIONE'
    
    ID_Risorsa = Column(Integer, ForeignKey('RISORSA.ID_Risorsa'), primary_key=True) 
    NumeroPostazione = Column(String(50), index=True)
    
    risorsa = relationship("RISORSA", back_populates="postazione")

class ATTREZZATURA(Base):
    __tablename__ = 'ATTREZZATURA'
    
    ID_Risorsa = Column(Integer, ForeignKey('RISORSA.ID_Risorsa'), primary_key=True)
    QuantitaTotale = Column(Integer, nullable=False) # Check >= 0
    
    risorsa = relationship("RISORSA", back_populates="attrezzatura")

class PRENOTAZIONE(Base):
    __tablename__ = 'PRENOTAZIONE'
    __table_args__ = (Index('idx_prenotazione_cliente', 'ID_Cliente'),
                      Index('idx_prenotazione_stato', 'Stato'))
    
    ID_Prenotazione = Column(Integer, primary_key=True, autoincrement=True)
    DataCreazione = Column(DATETIME, default=func.now())
    ImportoTotale = Column(DECIMAL(10, 2), nullable=False)
    Stato = Column(Enum('Confermata', 'Cancellata', 'In Attesa di Pagamento'), nullable=False)
    
    ID_Cliente = Column(Integer, ForeignKey('CLIENTE.ID_Cliente'), nullable=False) 
    
    # Relazione N:1 con CLIENTE 
    cliente = relationship("CLIENTE", back_populates="prenotazioni")
    
    # Relazione 1:1 con PAGAMENTO
    pagamento = relationship("PAGAMENTO", 
                             back_populates="prenotazione", 
                             uselist=False, 
                             cascade="all, delete-orphan")
    
    # Relazione 1:N con DETTAGLIO_PRENOTAZIONE
    dettagli = relationship("DETTAGLIO_PRENOTAZIONE", 
                            back_populates="prenotazione", 
                            cascade="all, delete-orphan")
    
    # Relazione 1:N con PRENOTAZIONE_SERVIZIO
    servizi_prenotati = relationship("PRENOTAZIONE_SERVIZIO", 
                                     back_populates="prenotazione", 
                                     cascade="all, delete-orphan")

class TARIFFA(Base):
    __tablename__ = 'TARIFFA'
    
    # Chiave primaria composita
    ID_Risorsa = Column(Integer, ForeignKey('RISORSA.ID_Risorsa'), primary_key=True)
    DataValidita = Column(DATE, primary_key=True)
    ID_FasciaOraria = Column(Integer, ForeignKey('FASCIA_ORARIA.ID_FasciaOraria'), primary_key=True)
    
    Prezzo = Column(DECIMAL(10, 2), nullable=False)
    
    # Relazioni N:1
    risorsa = relationship("RISORSA", back_populates="tariffe")
    fascia_oraria = relationship("FASCIA_ORARIA", back_populates="tariffe_risorsa")

class PAGAMENTO(Base):
    __tablename__ = 'PAGAMENTO'
    
    ID_Pagamento = Column(Integer, primary_key=True, autoincrement=True)
    DataPagamento = Column(DATETIME, nullable=False)
    Importo = Column(DECIMAL(10, 2), nullable=False)
    Metodo = Column(String(50))
    ID_Transazione = Column(String(255), unique=True)
    
    # Relazione 1:1 con PRENOTAZIONE
    ID_Prenotazione = Column(Integer, ForeignKey('PRENOTAZIONE.ID_Prenotazione'), nullable=False, unique=True)
    prenotazione = relationship("PRENOTAZIONE", back_populates="pagamento")

class TARIFFA_SERVIZIO(Base):
    __tablename__ = 'TARIFFA_SERVIZIO'
    
    ID_Servizio = Column(Integer, ForeignKey('SERVIZIO_AGGIUNTIVO.ID_Servizio'), primary_key=True)
    DataValidita = Column(DATE, primary_key=True)
    ID_FasciaOraria = Column(Integer, ForeignKey('FASCIA_ORARIA.ID_FasciaOraria'), primary_key=True)
    
    Prezzo = Column(DECIMAL(10, 2), nullable=False)
    
    # Relazioni N:1
    servizio = relationship("SERVIZIO_AGGIUNTIVO", back_populates="tariffe_servizio")
    fascia_oraria = relationship("FASCIA_ORARIA", back_populates="tariffe_servizio")

class DETTAGLIO_PRENOTAZIONE(Base):
    __tablename__ = 'DETTAGLIO_PRENOTAZIONE'
    __table_args__ = (Index('idx_disponibilita', 'ID_Risorsa', 'DataServizio', 'ID_FasciaOraria'),)
    
    ID_Prenotazione = Column(Integer, ForeignKey('PRENOTAZIONE.ID_Prenotazione'), primary_key=True)
    ID_Risorsa = Column(Integer, ForeignKey('RISORSA.ID_Risorsa'), primary_key=True)
    DataServizio = Column(DATE, primary_key=True)
    ID_FasciaOraria = Column(Integer, ForeignKey('FASCIA_ORARIA.ID_FasciaOraria'), primary_key=True)
    
    Quantita = Column(Integer, nullable=False, default=1)
    PrezzoUnitarioApplicato = Column(DECIMAL(10, 2), nullable=False)
    
    # Relazioni N:1
    prenotazione = relationship("PRENOTAZIONE", back_populates="dettagli")
    risorsa = relationship("RISORSA", back_populates="dettagli_prenotazione")
    fascia_oraria = relationship("FASCIA_ORARIA", back_populates="dettagli_prenotazione")

class PRENOTAZIONE_SERVIZIO(Base):
    __tablename__ = 'PRENOTAZIONE_SERVIZIO'
    __table_args__ = (Index('idx_prenotazioneservizio_servizio', 'ID_Servizio'),)
    
    ID_Prenotazione = Column(Integer, ForeignKey('PRENOTAZIONE.ID_Prenotazione'), primary_key=True)
    ID_Servizio = Column(Integer, ForeignKey('SERVIZIO_AGGIUNTIVO.ID_Servizio'), primary_key=True)
    
    Quantita = Column(Integer, nullable=False, default=1)
    PrezzoApplicato = Column(DECIMAL(10, 2), nullable=False)
    
    # Relazioni N:1
    prenotazione = relationship("PRENOTAZIONE", back_populates="servizi_prenotati")
    servizio = relationship("SERVIZIO_AGGIUNTIVO", back_populates="prenotazioni_servizi")


# --- 3. CREAZIONE TABELLE ---
print("Cancellazione tabelle esistenti (se presenti)...")
Base.metadata.drop_all(engine)
print("Creazione di tutte le tabelle definite nelle classi ORM...")
Base.metadata.create_all(engine)
print("Tabelle create con successo.")


# --- 4. POPOLAMENTO DATABASE (DML) ---

Session = sessionmaker(bind=engine)
session = Session()

def popola_database(session):
    """
    Popola il database con i dati di esempio.
    Usa session.add() e session.commit() (come da PDF pag. 67)
    """
    try:
        print("Inizio popolamento database...")
        
        # Fasce Orarie
        f_am = FASCIA_ORARIA(ID_FasciaOraria=1, Codice='AM', Descrizione='Mattina (9:00 - 13:00)')
        f_pm = FASCIA_ORARIA(ID_FasciaOraria=2, Codice='PM', Descrizione='Pomeriggio (14:00 - 19:00)')
        f_full = FASCIA_ORARIA(ID_FasciaOraria=3, Codice='FULL', Descrizione='Intera Giornata (Solo per tariffa)')
        
        # Clienti
        c_mario = CLIENTE(ID_Cliente=1, Nome='Mario', Cognome='Rossi', NumeroTelefono='3331111111')
        c_giulia = CLIENTE(ID_Cliente=2, Nome='Giulia', Cognome='Bianchi', NumeroTelefono='3332222222')
        c_luca = CLIENTE(ID_Cliente=3, Nome='Luca', Cognome='Verdi', NumeroTelefono='3334444444')
        # --- NUOVO CLIENTE ---
        c_anna = CLIENTE(ID_Cliente=4, Nome='Anna', Cognome='Neri', NumeroTelefono='3335556666')
        
        # Risorse
        r_a1 = RISORSA(ID_Risorsa=1, NomeRisorsa='A1', TipoRisorsa='Postazione', Descrizione='Prima Fila, lato sinistro')
        r_b5 = RISORSA(ID_Risorsa=2, NomeRisorsa='B5', TipoRisorsa='Postazione', Descrizione='Seconda Fila, centrale')
        r_lettino = RISORSA(ID_Risorsa=3, NomeRisorsa='Lettino', TipoRisorsa='Attrezzatura', Descrizione='Lettino singolo standard')
        # --- NUOVA RISORSA (SDRAIO) ---
        r_sdraio = RISORSA(ID_Risorsa=4, NomeRisorsa='Sdraio', TipoRisorsa='Attrezzatura', Descrizione='Sdraio singola standard')
        
        # Specializzazioni Risorse
        p_a1 = POSTAZIONE(ID_Risorsa=1, NumeroPostazione='111', risorsa=r_a1) # Associazione 1:1
        p_b5 = POSTAZIONE(ID_Risorsa=2, NumeroPostazione='215', risorsa=r_b5)
        a_lettino = ATTREZZATURA(ID_Risorsa=3, QuantitaTotale=50, risorsa=r_lettino)
        # --- NUOVA SPECIALIZZAZIONE (SDRAIO) ---
        a_sdraio = ATTREZZATURA(ID_Risorsa=4, QuantitaTotale=30, risorsa=r_sdraio)
        
        # Servizi
        s_bambino = SERVIZIO_AGGIUNTIVO(ID_Servizio=1, NomeServizio='Bambino', Descrizione='Supplemento per bambini')
        
        session.add_all([
            f_am, f_pm, f_full, 
            c_mario, c_giulia, c_luca, c_anna, # Aggiunta c_anna
            r_a1, r_b5, r_lettino, r_sdraio, # Aggiunta r_sdraio
            p_a1, p_b5, a_lettino, a_sdraio, # Aggiunta a_sdraio
            s_bambino
        ])
        
        session.commit() 
        print("Anagrafiche (Clienti, Risorse, Servizi, Fasce) create.")
        
        # Definizione delle tariffe
        data_validita = datetime.date(2025, 8, 15)
        # --- NUOVA DATA VALIDITA ---
        data_validita_nuova = datetime.date(2025, 8, 16)
        
        # Tariffe Postazione A1 (Risorsa 1) - 15/08
        t_a1_am = TARIFFA(risorsa=r_a1, DataValidita=data_validita, fascia_oraria=f_am, Prezzo=Decimal('25.00'))
        t_a1_pm = TARIFFA(risorsa=r_a1, DataValidita=data_validita, fascia_oraria=f_pm, Prezzo=Decimal('25.00'))
        t_a1_full = TARIFFA(risorsa=r_a1, DataValidita=data_validita, fascia_oraria=f_full, Prezzo=Decimal('40.00'))
        
        # Tariffe Lettino (Risorsa 3) - 15/08
        t_let_am = TARIFFA(risorsa=r_lettino, DataValidita=data_validita, fascia_oraria=f_am, Prezzo=Decimal('8.00'))
        t_let_pm = TARIFFA(risorsa=r_lettino, DataValidita=data_validita, fascia_oraria=f_pm, Prezzo=Decimal('8.00'))
        t_let_full = TARIFFA(risorsa=r_lettino, DataValidita=data_validita, fascia_oraria=f_full, Prezzo=Decimal('12.00'))
        
        # Tariffe Servizio Bambino - 15/08
        ts_bam_am = TARIFFA_SERVIZIO(servizio=s_bambino, DataValidita=data_validita, fascia_oraria=f_am, Prezzo=Decimal('5.00'))
        ts_bam_pm = TARIFFA_SERVIZIO(servizio=s_bambino, DataValidita=data_validita, fascia_oraria=f_pm, Prezzo=Decimal('5.00'))
        ts_bam_full = TARIFFA_SERVIZIO(servizio=s_bambino, DataValidita=data_validita, fascia_oraria=f_full, Prezzo=Decimal('8.00'))
        
        # Tariffa mancante per Scenario 2 (Risorsa 2) - 15/08
        t_b5_am = TARIFFA(risorsa=r_b5, DataValidita=data_validita, fascia_oraria=f_am, Prezzo=Decimal('20.00'))

        # --- INIZIO NUOVE TARIFFE ---
            
        # Tariffe A1 per il 16/08 (leggermente più care)
        t_a1_am_new = TARIFFA(risorsa=r_a1, DataValidita=data_validita_nuova, fascia_oraria=f_am, Prezzo=Decimal('30.00'))
        t_a1_pm_new = TARIFFA(risorsa=r_a1, DataValidita=data_validita_nuova, fascia_oraria=f_pm, Prezzo=Decimal('30.00'))
        t_a1_full_new = TARIFFA(risorsa=r_a1, DataValidita=data_validita_nuova, fascia_oraria=f_full, Prezzo=Decimal('50.00'))

        # Tariffe Lettino per il 16/08
        t_let_am_new = TARIFFA(risorsa=r_lettino, DataValidita=data_validita_nuova, fascia_oraria=f_am, Prezzo=Decimal('10.00'))
        t_let_pm_new = TARIFFA(risorsa=r_lettino, DataValidita=data_validita_nuova, fascia_oraria=f_pm, Prezzo=Decimal('10.00'))
        t_let_full_new = TARIFFA(risorsa=r_lettino, DataValidita=data_validita_nuova, fascia_oraria=f_full, Prezzo=Decimal('15.00'))

        # Tariffe Sdraio (per entrambe le date)
        t_sdraio_am = TARIFFA(risorsa=r_sdraio, DataValidita=data_validita, fascia_oraria=f_am, Prezzo=Decimal('7.00'))
        t_sdraio_pm = TARIFFA(risorsa=r_sdraio, DataValidita=data_validita, fascia_oraria=f_pm, Prezzo=Decimal('7.00'))
        t_sdraio_full = TARIFFA(risorsa=r_sdraio, DataValidita=data_validita, fascia_oraria=f_full, Prezzo=Decimal('10.00'))
        t_sdraio_pm_new = TARIFFA(risorsa=r_sdraio, DataValidita=data_validita_nuova, fascia_oraria=f_pm, Prezzo=Decimal('8.00'))

        # Tariffe Servizio Bambino per il 16/08
        ts_bam_am_new = TARIFFA_SERVIZIO(servizio=s_bambino, DataValidita=data_validita_nuova, fascia_oraria=f_am, Prezzo=Decimal('6.00'))
        ts_bam_pm_new = TARIFFA_SERVIZIO(servizio=s_bambino, DataValidita=data_validita_nuova, fascia_oraria=f_pm, Prezzo=Decimal('6.00'))
        ts_bam_full_new = TARIFFA_SERVIZIO(servizio=s_bambino, DataValidita=data_validita_nuova, fascia_oraria=f_full, Prezzo=Decimal('10.00'))
        
        # --- FINE NUOVE TARIFFE ---
        
        session.add_all([
            # Tariffe esistenti
            t_a1_am, t_a1_pm, t_a1_full,
            t_let_am, t_let_pm, t_let_full,
            ts_bam_am, ts_bam_pm, ts_bam_full,
            t_b5_am,
            # Nuove tariffe
            t_a1_am_new, t_a1_pm_new, t_a1_full_new,
            t_let_am_new, t_let_pm_new, t_let_full_new,
            t_sdraio_am, t_sdraio_pm, t_sdraio_full, t_sdraio_pm_new,
            ts_bam_am_new, ts_bam_pm_new, ts_bam_full_new
        ])
        session.commit()
        print("Tariffe create (incluse quelle aggiuntive).")


        # --- Simulazione prenotazioni ---
        
        # SCENARIO 1: Giulia Bianchi (Cliente 2), Postazione A1 (Risorsa 1), FULL - 15/08
        
        p_101 = PRENOTAZIONE(
            ID_Prenotazione=101, 
            ID_Cliente=c_giulia.ID_Cliente, # o cliente=c_giulia
            ImportoTotale=Decimal('48.00'), 
            Stato='Confermata'
        )
        
        # Assegnazione dettagli e servizi usando la relationship
        p_101.dettagli = [
            DETTAGLIO_PRENOTAZIONE(
                risorsa=r_a1, DataServizio=data_validita, Quantita=1, 
                PrezzoUnitarioApplicato=Decimal('20.00'), fascia_oraria=f_am
            ),
            DETTAGLIO_PRENOTAZIONE(
                risorsa=r_a1, DataServizio=data_validita, Quantita=1, 
                PrezzoUnitarioApplicato=Decimal('20.00'), fascia_oraria=f_pm
            )
        ]
        p_101.servizi_prenotati = [
            PRENOTAZIONE_SERVIZIO(
                servizio=s_bambino, Quantita=1, PrezzoApplicato=Decimal('8.00')
            )
        ]
        
        session.add(p_101)
        print("Scenario 1 (Prenotazione 101) aggiunto.")

        # SCENARIO 2: Mario Rossi (Cliente 1), Postazione B5 (Risorsa 2), AM - 15/08
        p_102 = PRENOTAZIONE(
            ID_Prenotazione=102, 
            cliente=c_mario, 
            ImportoTotale=Decimal('20.00'), 
            Stato='Confermata'
        )
        p_102.dettagli = [
            DETTAGLIO_PRENOTAZIONE(
                risorsa=r_b5, DataServizio=data_validita, Quantita=1,
                PrezzoUnitarioApplicato=Decimal('20.00'), fascia_oraria=f_am
            )
        ]
        session.add(p_102)
        print("Scenario 2 (Prenotazione 102) aggiunto.")
        
        # SCENARIO 3: Luca Verdi (Cliente 3), 3 Lettini (Risorsa 3), PM - 15/08
        p_103 = PRENOTAZIONE(
            ID_Prenotazione=103,
            cliente=c_luca,
            ImportoTotale=Decimal('24.00'),
            Stato='In Attesa di Pagamento'
        )
        p_103.dettagli = [
            DETTAGLIO_PRENOTAZIONE(
                risorsa=r_lettino, DataServizio=data_validita, Quantita=3,
                PrezzoUnitarioApplicato=Decimal('8.00'), fascia_oraria=f_pm
            )
        ]
        session.add(p_103)
        print("Scenario 3 (Prenotazione 103) aggiunto.")
        
        # --- INIZIO NUOVI SCENARI ---

        # SCENARIO 4: Mario Rossi (Cliente 1) prenota 2 Lettini (R3) per MATTINA (AM) il 16/08
        p_104 = PRENOTAZIONE(
            ID_Prenotazione=104, 
            cliente=c_mario, 
            ImportoTotale=Decimal('20.00'), # 2 * 10.00 (tariffa 16/08)
            Stato='Confermata'
        )
        p_104.dettagli = [
            DETTAGLIO_PRENOTAZIONE(
                risorsa=r_lettino, DataServizio=data_validita_nuova, Quantita=2,
                PrezzoUnitarioApplicato=Decimal('10.00'), fascia_oraria=f_am
            )
        ]
        session.add(p_104)
        print("Scenario 4 (Prenotazione 104) aggiunto.")

        # SCENARIO 5: Anna Neri (Cliente 4) prenota 1 Sdraio (R4) per PM il 15/08 + 1 Bambino
        p_105 = PRENOTAZIONE(
            ID_Prenotazione=105, 
            cliente=c_anna, 
            ImportoTotale=Decimal('12.00'), # 7.00 (Sdraio PM 15/08) + 5.00 (Bambino PM 15/08)
            Stato='Confermata'
        )
        p_105.dettagli = [
            DETTAGLIO_PRENOTAZIONE(
                risorsa=r_sdraio, DataServizio=data_validita, Quantita=1,
                PrezzoUnitarioApplicato=Decimal('7.00'), fascia_oraria=f_pm
            )
        ]
        p_105.servizi_prenotati = [
            PRENOTAZIONE_SERVIZIO(
                servizio=s_bambino, Quantita=1, PrezzoApplicato=Decimal('5.00')
            )
        ]
        session.add(p_105)
        print("Scenario 5 (Prenotazione 105) aggiunto.")

        # SCENARIO 6: Giulia Bianchi (Cliente 2) prenota la stessa postazione A1 (R1) il 16/08
        p_106 = PRENOTAZIONE(
            ID_Prenotazione=106, 
            cliente=c_giulia, 
            ImportoTotale=Decimal('30.00'), # Prezzo AM del 16/08
            Stato='Confermata'
        )
        p_106.dettagli = [
            DETTAGLIO_PRENOTAZIONE(
                risorsa=r_a1, DataServizio=data_validita_nuova, Quantita=1, 
                PrezzoUnitarioApplicato=Decimal('30.00'), fascia_oraria=f_am
            )
        ]
        session.add(p_106)
        print("Scenario 6 (Prenotazione 106) aggiunto.")
        
        # --- FINE NUOVI SCENARI ---
        
        # INSERIMENTO DI UN PAGAMENTO
        pag_201 = PAGAMENTO(
            ID_Pagamento=201, 
            DataPagamento=datetime.datetime.now(),
            Importo=Decimal('48.00'),
            Metodo='Carta di Credito',
            ID_Transazione='txn_live_987654321',
            prenotazione=p_101 # Associazione 1:1
        )
        session.add(pag_201)
        print("Pagamento 201 (per P101) aggiunto.")
        
        # Commit finale per tutte le prenotazioni e pagamenti

        # --- VALIDAZIONI SEMPLICI PRIMA DEL COMMIT ---
        # 1) Vietare 'FULL' nei dettagli prenotazione (FULL serve solo per tariffe)
        all_dettagli = session.query(DETTAGLIO_PRENOTAZIONE).all()
        for d in all_dettagli:
            # Se la fascia caricata è FULL, blocca
            if d.fascia_oraria and getattr(d.fascia_oraria, 'Codice', None) == 'FULL':
                raise Exception("FULL non ammesso in DETTAGLIO_PRENOTAZIONE (solo per tariffazione)")
        
        # 2) Prevenire doppie prenotazioni su Postazioni
        # 3) Prevenire overbooking su Attrezzature (QuantitaTotale)
        chiave_totale = {}  # (ID_Risorsa, DataServizio, ID_FasciaOraria) -> totale prenotato (solo Attrezzature)
        occupate = set()    # chiavi già occupate (solo Postazioni)
        for d in all_dettagli:
            chiave = (d.ID_Risorsa, d.DataServizio, d.ID_FasciaOraria)
            r_obj = session.query(RISORSA).get(d.ID_Risorsa)
            if r_obj and r_obj.TipoRisorsa == 'Postazione':
                if chiave in occupate:
                    raise Exception(f"Postazione già occupata per Risorsa {d.ID_Risorsa} il {d.DataServizio} in fascia {d.ID_FasciaOraria}")
                occupate.add(chiave)
            elif r_obj and r_obj.TipoRisorsa == 'Attrezzatura':
                # somma progressiva
                tot = chiave_totale.get(chiave, 0) + (d.Quantita or 0)
                # capacità disponibile
                a_obj = session.query(ATTREZZATURA).get(d.ID_Risorsa)
                cap = a_obj.QuantitaTotale if a_obj else 0
                if tot > cap:
                    raise Exception(f"Overbooking attrezzatura (Risorsa {d.ID_Risorsa}) per {d.DataServizio} in fascia {d.ID_FasciaOraria}: {tot}>{cap}")
                chiave_totale[chiave] = tot
        
        # 4) Ricalcolo ImportoTotale come somma dettagli+servizi (coerenza economica)
        tutte_pren = session.query(PRENOTAZIONE).all()
        for p in tutte_pren:
            totale = Decimal('0.00')
            for d in p.dettagli:
                q = Decimal(str(d.Quantita or 0))
                prezzo = d.PrezzoUnitarioApplicato or Decimal('0.00')
                totale += prezzo * q
            for s in p.servizi_prenotati:
                q = Decimal(str(s.Quantita or 0))
                prezzo = s.PrezzoApplicato or Decimal('0.00')
                totale += prezzo * q
            p.ImportoTotale = totale

        session.commit()
        print("Popolamento completato.")
        
    except Exception as e:
        print(f"Errore durante il popolamento: {e}")
        session.rollback()
    
def dimostra_crud(session):
    """
    Dimostra le operazioni CRUD (Create, Read, Update, Delete)
    come richiesto dall'E-tivity 4 
    """
    print("\n--- DIMOSTRAZIONE OPERAZIONI CRUD ---")
    
    # 1. CREATE (Già fatto in popola_database)
    print("\n--- 1. CREATE ---")
    print("Dati creati tramite la funzione popola_database().")
    
    # 2. READ (SELECT)
    print("\n--- 2. READ (SELECT) ---")
    
    # Esempio 1: Lettura semplice (tutti i clienti)
    print("Query: Tutti i clienti (session.query(CLIENTE).all())")
    tutti_clienti = session.query(CLIENTE).all()
    for c in tutti_clienti:
        print(f"  [ID: {c.ID_Cliente}] Nome: {c.Nome} {c.Cognome}, Tel: {c.NumeroTelefono}")
        
    # Esempio 2: Lettura con filtro (singolo cliente)
    print("\nQuery: Cliente con Cognome 'Rossi' (filter())")
    mario = session.query(CLIENTE).filter(CLIENTE.Cognome == 'Rossi').first() #
    if mario:
        print(f"  Trovato: {mario.Nome} {mario.Cognome}")
        
    # Esempio 3: Lettura con JOIN
    print("\nQuery: Prenotazioni di 'Giulia Bianchi' (join())")
    # Troviamo le prenotazioni facendo un join esplicito
    prenotazioni_giulia = session.query(PRENOTAZIONE).\
                            join(CLIENTE).\
                            filter(CLIENTE.Nome == 'Giulia', CLIENTE.Cognome == 'Bianchi').all()
    
    for p in prenotazioni_giulia:
        print(f"  [P_ID: {p.ID_Prenotazione}] Stato: {p.Stato}, Importo: {p.ImportoTotale}")
        # Grazie alle relationship, possiamo navigare gli oggetti correlati
        for d in p.dettagli:
            print(f"    -> Dettaglio: Risorsa ID {d.ID_Risorsa}, Qta {d.Quantita}")
            
    # 3. UPDATE
    print("\n--- 3. UPDATE ---")
    print("Azione: Aggiornamento numero di telefono di 'Luca Verdi'...")
    luca = session.query(CLIENTE).filter(CLIENTE.Cognome == 'Verdi').first()
    if luca:
        vecchio_tel = luca.NumeroTelefono
        luca.NumeroTelefono = '3339998888'
        session.commit()
        print(f"  Telefono aggiornato. Vecchio: {vecchio_tel}, Nuovo: {luca.NumeroTelefono}")
    else:
        print("  Cliente 'Luca Verdi' non trovato.")
        
    # 4. DELETE
    print("\n--- 4. DELETE (CON CASCADE) ---")
    print("Azione: Cancellazione Prenotazione 103 ('In Attesa di Pagamento')")
    
    p_103 = session.query(PRENOTAZIONE).get(103)
    
    if p_103:
        # Controlla i dettagli prima di cancellare
        dettagli_p103 = session.query(DETTAGLIO_PRENOTAZIONE)\
                               .filter(DETTAGLIO_PRENOTAZIONE.ID_Prenotazione == 103).count()
        print(f"  Prima: Trovata P103. Numero dettagli associati: {dettagli_p103}")
        
        # Cancella
        session.delete(p_103)
        session.commit()
        
        # Verifica la cancellazione a cascata
        dettagli_p103_post = session.query(DETTAGLIO_PRENOTAZIONE)\
                                    .filter(DETTAGLIO_PRENOTAZIONE.ID_Prenotazione == 103).count()
        print(f"  Dopo: P103 cancellata. Numero dettagli associati: {dettagli_p103_post}")
    else:
        print("  Prenotazione 103 non trovata.")

# 5. ESECUZIONE
try:
    # Popola il database con i dati
    popola_database(session)
    
    # Dimostra le operazioni CRUD
    dimostra_crud(session)
    
except Exception as e:
    print(f"Errore generale nell'esecuzione: {e}")
    session.rollback()
finally:
    # Chiusura sessione
    session.close()
    print("\nSessione chiusa. Script completato.")