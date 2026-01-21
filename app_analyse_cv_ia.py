import sys, os, json, requests, re

from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QFileDialog, QLineEdit,
    QVBoxLayout, QGroupBox, QCheckBox, QButtonGroup, QRadioButton, QGridLayout,
    QTextEdit, QComboBox, QHBoxLayout, QScrollArea, QSplitter
)
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import Qt

from PyPDF2 import PdfReader

#########<
API_KEY = " ### "    
MODEL_NAME = "deepseek/deepseek-chat-v3-0324:free"
headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
#########>
def resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

#########<
def extract_text_from_pdf(file_path):
    reader = PdfReader(file_path)
    all_text = "".join(page.extract_text() or "" for page in reader.pages)
    return all_text.strip()

def call_deepseek_cv_analysis(cv_text, poste, niveau, experience,
                            domaines, comp_spec, comp_trans, comp_comport,
                            niveaux_requis, langues):
    cv_text = cv_text[:3000]
    prompt = (
        f"Tu es un assistant RH. Analyse ce CV pour un poste de {poste}.\n"
        f"Niveau académique requis = {niveau}, Expérience = {experience}.\n"
        f"Domaines = {domaines}. Compétences spécifiques = {comp_spec}. "
        f"Compétences transversales = {comp_trans}. Compétences comportementales = {comp_comport}. "
        f"Langues requises = {langues}. "
        f"Niveaux requis de compétence (chaque compétence avec son niveau 1,2,3 ou 4) = {json.dumps(niveaux_requis, ensure_ascii=False)}.\n"
        f"**Tu ne dois pas faire d'inférences implicites sur les compétences en langues ou autres éléments.**\n"
        f"**Si la maîtrise d’une langue requise n’est pas mentionnée dans le CV, considère cela comme un point faible.**\n"
        f"Pour le niveau académique, tout niveau supérieur au niveau requis doit être considéré comme suffisant et un point fort.\n"
        f"**Un master, quel que soit son intitulé, est considéré comme satisfaisant si le niveau requis est 'Master'.**\n"
        f"**Tu ne dois pas écrire 'Niveau académique supérieur au requis' si le niveau requis est déjà 'Master'.**\n"
        f"**Si l'expérience requise est formulée comme '5+ ans', toute expérience égale ou supérieure à 5 ans doit être considérée comme conforme.**\n"
        f"Renvoie uniquement un JSON structuré avec les clés : "
        f"'Score_de_matching', 'Points_forts', 'Points_faibles', 'Décision', 'Justification'.\n"
        f"Le score doit être un entier 0–100. Décision ∈ ['Retenu','Convoqué pour un entretien','À évaluer manuellement','Non retenu'].\n"
        f"Tout doit être en français. JSON pur sans texte autour.\n\n"
        f"CV:\n{cv_text}"
    )
    
    data = {"model": MODEL_NAME,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
            "max_tokens": 2000}
    try:
        resp = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=data)
        content = resp.json()["choices"][0]["message"]["content"]
        json_str = re.search(r"\{.*\}", content, re.DOTALL)
        return json.loads(json_str.group(0)) if json_str else {}
    except Exception as e:
        return {"Erreur": str(e)}
#########>

class CVAnalyzerApp(QWidget):
    def __init__(self):
        super().__init__()
        self.cv_files = []
        self.setWindowTitle("Analyse de CV Nareva – IA RH")
        self.setWindowIcon(QIcon(resource_path("nareva_logo.ico")))
        self.resize(1100, 800)
        self.apply_styles()
        self.init_ui()

    def apply_styles(self):
        self.setStyleSheet("""
            QWidget { background-color: #f5f7f5; font-family: 'Segoe UI', Arial; font-size: 13px; }
            QGroupBox { border: 2px solid #1b5e20; border-radius: 6px; margin-top: 12px;
                        padding: 6px; font-weight: bold; color: #1b5e20; background-color: #ffffff; }
            QLabel { color: #004d40; font-weight: bold; }
            QPushButton { background-color: #388e3c; color: white; border-radius: 5px; padding: 6px 12px; font-weight: bold; }
            QPushButton:hover { background-color: #2e7d32; }
            QRadioButton, QCheckBox { padding: 3px; }
            QComboBox { background-color: #ffffff; padding: 4px; }
            QLineEdit { background-color: #ffffff; border: 1px solid #bdbdbd; padding: 4px; }
            QTextEdit { background-color: #e8f5e9; border: 1px solid #a5d6a7; padding: 6px; }
        """)

    def init_ui(self):
        input_container = QWidget()
        input_layout = QVBoxLayout(input_container)

        # Upload
        self.label = QLabel("Choisissez plusieurs fichiers PDF de CV :")
        h_upload = QHBoxLayout()
        self.upload_btn = QPushButton("Téléverser les CVs")
        self.upload_btn.clicked.connect(self.load_files)
        self.reset_btn = QPushButton("Réinitialiser la sélection")
        self.reset_btn.clicked.connect(self.reset_files)
        h_upload.addWidget(self.upload_btn)
        h_upload.addWidget(self.reset_btn)
        input_layout.addWidget(self.label)
        input_layout.addLayout(h_upload)

        # Direction et poste
        self.direction_group = QGroupBox("Direction et Poste")
        dir_layout = QVBoxLayout()
        self.direction_combo = QComboBox()
        self.direction_combo.addItems(["Directions Transversales","Directions des Opérations","Direction Business Dev","Direction Stratégie and Power to X"])
        self.direction_combo.currentIndexChanged.connect(self.update_postes)
        dir_layout.addWidget(QLabel("Direction :"))
        dir_layout.addWidget(self.direction_combo)
        dir_layout.addWidget(QLabel("Poste :"))
        self.poste_combo = QComboBox()
        self.poste_combo.currentIndexChanged.connect(self.check_autre_poste)
        dir_layout.addWidget(self.poste_combo)
        self.poste_autre_edit = QLineEdit()
        self.poste_autre_edit.setPlaceholderText("Saisir un poste personnalisé")
        self.poste_autre_edit.setVisible(False)
        dir_layout.addWidget(self.poste_autre_edit)
        self.direction_group.setLayout(dir_layout)
        input_layout.addWidget(self.direction_group)
        self.update_postes()

        # Niveau académique
        self.niveau_group = QGroupBox("Niveau académique requis")
        niv_layout = QHBoxLayout()
        self.niveau_button_group = QButtonGroup()
        for n in ["Licence","Master","Ingénieur","Doctorat"]:
            rb = QRadioButton(n)
            self.niveau_button_group.addButton(rb)
            niv_layout.addWidget(rb)
        self.niveau_group.setLayout(niv_layout)
        input_layout.addWidget(self.niveau_group)

        # Expérience
        self.exp_group = QGroupBox("Expérience requise")
        exp_layout = QHBoxLayout()
        self.exp_button_group = QButtonGroup()
        for e in ["0-2 ans","3-5 ans","5+ ans"]:
            rb = QRadioButton(e)
            self.exp_button_group.addButton(rb)
            exp_layout.addWidget(rb)
        self.exp_group.setLayout(exp_layout)
        input_layout.addWidget(self.exp_group)

        # Domaines recherchés
        self.domaines_group = QGroupBox("Domaines recherchés")
        domaines_layout = QGridLayout()
        self.domaines_checkboxes = []
        domaines_list = ["IA","ML","DL","Big Data","Data Science","Énergie","IT","Maintenance","Projet","RH","Achats","Droit"]
        for i,d in enumerate(domaines_list):
            cb = QCheckBox(d)
            self.domaines_checkboxes.append(cb)
            domaines_layout.addWidget(cb, i//4, i%4)
        self.domaines_group.setLayout(domaines_layout)
        input_layout.addWidget(self.domaines_group)

        # Langues requises
        self.langues_group = QGroupBox("Langues requises")
        langues_layout = QHBoxLayout()
        self.langues_checkboxes = []
        for l in ["Français","Anglais","Arabe","Espagnol"]:
            cb = QCheckBox(l)
            self.langues_checkboxes.append(cb)
            langues_layout.addWidget(cb)
        self.langues_group.setLayout(langues_layout)
        input_layout.addWidget(self.langues_group)

        niveau_opts = ["1","2","3","4"]

        # Compétences Spécifiques
        self.spec_group = QGroupBox("Compétences Spécifiques")
        spec_layout = QGridLayout()
        self.spec_checkboxes = []
        self.spec_levels = []
        comp_spec = [
            "Achats et logistique","Administration des systèmes SI","Applications SI",
            "Architecture des systèmes d'informations","Conduite d'une mission d'audit interne",
            "Connaissance marché IT","Cybersécurité","Déploiement de la Politique QHSE et RSE",
            "Digital","Due Diligence Technique","Développement des compétences","Etudes de faisabilité",
            "Infrastructures Réseaux","Gestion budgétaire","Logiciels d'ingénierie",
            "Normes et référentiels Audit","Normes et standards construction",
            "Programmation d'outils d'aide à la décision","Relations Sociales",
            "Stratégie IT et Digitale","Technologies Energie et Eau"
        ]
        for i,c in enumerate(comp_spec):
            cb = QCheckBox(c)
            combo = QComboBox()
            combo.addItems(niveau_opts)
            self.spec_checkboxes.append(cb)
            self.spec_levels.append(combo)
            hbox = QHBoxLayout()
            hbox.addWidget(cb)
            hbox.addWidget(combo)
            spec_layout.addLayout(hbox, i//2, i%2)
        # zone "autre"
        row_autre = (len(comp_spec)//2)+1
        self.spec_autre_edit = QLineEdit()
        self.spec_autre_edit.setPlaceholderText("Saisir compétence puis cliquer sur")
        self.spec_autre_add_btn = QPushButton("Ajouter")
        self.spec_autre_add_btn.clicked.connect(self.add_spec_autre)
        h_autre = QHBoxLayout()
        h_autre.addWidget(self.spec_autre_edit)
        h_autre.addWidget(self.spec_autre_add_btn)
        spec_layout.addLayout(h_autre, row_autre, 0, 1, 2)
        self.spec_group.setLayout(spec_layout)
        input_layout.addWidget(self.spec_group)

        # Compétences Transversales
        self.trans_group = QGroupBox("Compétences Transversales")
        trans_layout = QGridLayout()
        self.trans_checkboxes = []
        self.trans_levels = []
        comp_trans = [
            "Connaissances financières","Exigences légales et réglementaires",
            "Analyse des Risques","Gestion contractuelle","Management de projet","Négociation"
        ]
        for i,c in enumerate(comp_trans):
            cb = QCheckBox(c)
            combo = QComboBox()
            combo.addItems(niveau_opts)
            self.trans_checkboxes.append(cb)
            self.trans_levels.append(combo)
            hbox = QHBoxLayout()
            hbox.addWidget(cb)
            hbox.addWidget(combo)
            trans_layout.addLayout(hbox, i//2, i%2)
        row_trans_autre = (len(comp_trans)//2)+1
        self.trans_autre_edit = QLineEdit()
        self.trans_autre_edit.setPlaceholderText("Saisir compétence puis cliquer sur")
        self.trans_autre_add_btn = QPushButton("Ajouter")
        self.trans_autre_add_btn.clicked.connect(self.add_trans_autre)
        h_trans_autre = QHBoxLayout()
        h_trans_autre.addWidget(self.trans_autre_edit)
        h_trans_autre.addWidget(self.trans_autre_add_btn)
        trans_layout.addLayout(h_trans_autre, row_trans_autre, 0, 1, 2)
        self.trans_group.setLayout(trans_layout)
        input_layout.addWidget(self.trans_group)

        # Compétences Comportementales
        self.comp_group = QGroupBox("Compétences Comportementales")
        comp_layout = QGridLayout()
        self.comp_checkboxes = []
        self.comp_levels = []
        comp_comport = [
            "Changement, adaptation, créativité","Collaboration et co-construction",
            "Développement des autres","Impact et persuasion","Orientation action et résultat"
        ]
        for i,c in enumerate(comp_comport):
            cb = QCheckBox(c)
            combo = QComboBox()
            combo.addItems(niveau_opts)
            self.comp_checkboxes.append(cb)
            self.comp_levels.append(combo)
            hbox = QHBoxLayout()
            hbox.addWidget(cb)
            hbox.addWidget(combo)
            comp_layout.addLayout(hbox, i//2, i%2)
        row_comp_autre = (len(comp_comport)//2)+1
        self.comp_autre_edit = QLineEdit()
        self.comp_autre_edit.setPlaceholderText("Saisir compétence puis cliquer sur")
        self.comp_autre_add_btn = QPushButton("Ajouter")
        self.comp_autre_add_btn.clicked.connect(self.add_comp_autre)
        h_comp_autre = QHBoxLayout()
        h_comp_autre.addWidget(self.comp_autre_edit)
        h_comp_autre.addWidget(self.comp_autre_add_btn)
        comp_layout.addLayout(h_comp_autre, row_comp_autre, 0, 1, 2)
        self.comp_group.setLayout(comp_layout)
        input_layout.addWidget(self.comp_group)

        # Analyse
        self.analyze_btn = QPushButton("Analyser les CVs")
        self.analyze_btn.clicked.connect(self.analyze_cvs)
        input_layout.addWidget(self.analyze_btn)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(input_container)
        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)
        self.output_text.setHtml("<i>Résultats affichés ici...</i>")
        splitter = QSplitter(Qt.Vertical)
        splitter.addWidget(scroll_area)
        splitter.addWidget(self.output_text)
        splitter.setSizes([400, 400])
        main_layout = QVBoxLayout()
        main_layout.addWidget(splitter)
        self.setLayout(main_layout)

    def update_postes(self):
        self.poste_combo.clear()
        direction = self.direction_combo.currentText()
        if direction == "Directions Transversales":
            postes = ["Chargé Support Achats","Juriste Junior","Juriste Sénior","Responsable Juridique","Responsable RH","Responsable Formation","Auditeur Junior","Auditeur Senior","Autre..."]
        elif direction == "Directions des Opérations":
            postes = ["Head of IT and Digital","Responsable Informatique","Autre..."]
        elif direction == "Direction Business Dev":
            postes = ["Business Analyst","Data Analyst","Energy Analyst","Environmental Scientist","Manager","Project Engineer","Responsable Études Potentiel Vent","Autre..."]
        else:
            postes = ["Autre..."]
        self.poste_combo.addItems(postes)

    def add_spec_autre(self):
        text = self.spec_autre_edit.text().strip()
        if text:
            cb = QCheckBox(text)
            combo = QComboBox()
            combo.addItems(["1","2","3","4"])
            self.spec_checkboxes.append(cb)
            self.spec_levels.append(combo)
            layout = self.spec_group.layout()
            row = layout.rowCount()
            hbox = QHBoxLayout()
            hbox.addWidget(cb)
            hbox.addWidget(combo)
            layout.addLayout(hbox, row, 0, 1, 2)
            self.spec_autre_edit.clear()

    def add_trans_autre(self):
        text = self.trans_autre_edit.text().strip()
        if text:
            cb = QCheckBox(text)
            combo = QComboBox()
            combo.addItems(["1","2","3","4"])
            self.trans_checkboxes.append(cb)
            self.trans_levels.append(combo)
            layout = self.trans_group.layout()
            row = layout.rowCount()
            hbox = QHBoxLayout()
            hbox.addWidget(cb)
            hbox.addWidget(combo)
            layout.addLayout(hbox, row, 0, 1, 2)
            self.trans_autre_edit.clear()

    def add_comp_autre(self):
        text = self.comp_autre_edit.text().strip()
        if text:
            cb = QCheckBox(text)
            combo = QComboBox()
            combo.addItems(["1","2","3","4"])
            self.comp_checkboxes.append(cb)
            self.comp_levels.append(combo)
            layout = self.comp_group.layout()
            row = layout.rowCount()
            hbox = QHBoxLayout()
            hbox.addWidget(cb)
            hbox.addWidget(combo)
            layout.addLayout(hbox, row, 0, 1, 2)
            self.comp_autre_edit.clear()

    def check_autre_poste(self):
        self.poste_autre_edit.setVisible(self.poste_combo.currentText() == "Autre...")

    def load_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Choisir les fichiers PDF", "", "PDF Files (*.pdf)")
        if files:
            for f in files:
                if f not in self.cv_files: self.cv_files.append(f)
            noms = [os.path.basename(f) for f in self.cv_files]
            self.label.setText(f"{len(self.cv_files)} CV(s) sélectionné(s): {', '.join(noms)}")

    def reset_files(self):
        self.cv_files = []
        self.label.setText("Choisissez plusieurs fichiers PDF de CV :")
        
    def analyze_cvs(self):
        if not self.cv_files:
            self.output_text.setHtml("<b style='color:red;'> Aucun CV sélectionné.</b>")
            return
        poste = self.poste_autre_edit.text().strip() if self.poste_combo.currentText()=="Autre..." else self.poste_combo.currentText()
        niveau = next((b.text() for b in self.niveau_button_group.buttons() if b.isChecked()), "")
        exp = next((b.text() for b in self.exp_button_group.buttons() if b.isChecked()), "")
        domaines = [cb.text() for cb in self.domaines_checkboxes if cb.isChecked()]
        langues = [cb.text() for cb in self.langues_checkboxes if cb.isChecked()]

        comp_spec = [cb.text() for cb in self.spec_checkboxes if cb.isChecked()]
        comp_trans = [cb.text() for cb in self.trans_checkboxes if cb.isChecked()]
        comp_comport = [cb.text() for cb in self.comp_checkboxes if cb.isChecked()]

        niveaux_requis = {}
        for cb, combo in zip(self.spec_checkboxes, self.spec_levels):
            if cb.isChecked():
                niveaux_requis[cb.text()] = combo.currentText()
        for cb, combo in zip(self.trans_checkboxes, self.trans_levels):
            if cb.isChecked():
                niveaux_requis[cb.text()] = combo.currentText()
        for cb, combo in zip(self.comp_checkboxes, self.comp_levels):
            if cb.isChecked():
                niveaux_requis[cb.text()] = combo.currentText()

        self.output_text.clear()

        results = []  # liste pour stocker (score, nom_fichier, res)

        for f in self.cv_files:
            txt = extract_text_from_pdf(f)
            res = call_deepseek_cv_analysis(
                txt, poste, niveau, exp, domaines,
                comp_spec, comp_trans, comp_comport,
                niveaux_requis, langues
            )
            if "Erreur" in res:
                # on stocke avec score = -1 pour forcer à la fin
                results.append((-1, f, {"Erreur": res["Erreur"]}))
            else:
                score = res.get("Score_de_matching", 0)
                results.append((score, f, res))

        # 🔽 tri décroissant par score
        results.sort(key=lambda x: x[0], reverse=True)

        # affichage dans l’ordre trié
        for score, f, res in results:
            if "Erreur" in res:
                self.output_text.append(
                    f"<h3 style='color:red;'> {os.path.basename(f)} – Erreur : {res['Erreur']}</h3><hr>"
                )
            else:
                decision = res.get("Décision", "N/A")
                justification = res.get("Justification", "")
                pts_forts = "<br>".join(f" {p}" for p in res.get("Points_forts", []))
                pts_faibles = "<br>".join(f" {p}" for p in res.get("Points_faibles", []))

                self.output_text.append(
                    f"""
                    <h2 style='color:#1b5e20;'>{os.path.basename(f)}</h2>
                    <p><b>Score de matching :</b> <span style='color:#2e7d32;font-size:16px;'>{score} %</span></p>
                    <p><b>Décision :</b> <span style='color:#1565c0;'>{decision}</span></p>
                    <p><b>Points forts :</b><br>{pts_forts or 'Aucun point fort détecté'}</p>
                    <p><b>Points faibles :</b><br>{pts_faibles or 'Aucun point faible détecté'}</p>
                    <p><b>Justification :</b><br>{justification}</p>
                    <hr>
                    """
                )
            
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(resource_path("nareva_logo.ico")))
    ex = CVAnalyzerApp()
    ex.show()
    sys.exit(app.exec_())