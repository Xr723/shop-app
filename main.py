import json, os
from datetime import date
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.label import Label

FILE = 'shop_app.json'
PURPLE = (0.44, 0.29, 0.40, 1)

def btn(t, s=20):
    return Button(text=t, font_size=s, background_color=PURPLE)

def inp(h, f=None):
    return TextInput(hint_text=h, input_filter=f)

class Shop(App):
    def build(self):
        self.D = {'products': [], 'clients': [], 'sales': [], 'code': 1000, 'invoice': 0}
        if os.path.exists(FILE):
            try:
                self.D.update(json.load(open(FILE, encoding='utf-8')))
            except:
                pass
        self.clients = []
        for c in self.D['clients']:
            if isinstance(c, list):
                c = {'name': c[0], 'phone': c[1], 'credit': 0}
            self.clients.append(c)
        self.D['clients'] = self.clients
        self.box = BoxLayout(orientation='vertical', padding=15, spacing=8)
        self.home()
        return self.box

    def save(self):
        f = open(FILE, 'w', encoding='utf-8')
        json.dump(self.D, f, ensure_ascii=False)
        f.close()

    def screen(self):
        self.box.clear_widgets()
        b = btn('< Retour', 18)
        b.size_hint_y = 0.1
        b.bind(on_press=lambda x: self.home())
        self.box.add_widget(b)

    def add(self, *widgets):
        for w in widgets:
            self.box.add_widget(w)

    def home(self):
        self.box.clear_widgets()
        self.add(Label(text='Systeme du magasin', font_size=30))
        low = [p['name'] for p in self.D['products'] if p['qty'] <= 5]
        if low:
            self.add(Label(text='!! Stock faible: ' + ', '.join(low), color=(1, 0.3, 0.3, 1)))
        grid = GridLayout(cols=2, spacing=10)
        items = [('Stock', self.stock), ('Vente', self.vente),
                 ('Clients', self.clients_screen), ('Rapports', self.rapports)]
        for text, fn in items:
            b = btn(text, 24)
            b.bind(on_press=lambda x, f=fn: f())
            grid.add_widget(b)
        self.add(grid)

    def ptext(self, lst=None):
        if lst is None:
            lst = self.D['products']
        if not lst:
            return 'Aucun produit'
        lines = []
        for p in lst:
            line = str(p['code']) + ' | ' + p['name'] + ' | vente ' + str(p['sell']) + ' | stock ' + str(p['qty'])
            if p['qty'] <= 5:
                line += ' !! FAIBLE'
            lines.append(line)
        return '\n'.join(lines)

    def stock(self):
        self.screen()
        self.i_name = inp('Nom du produit')
        self.i_buy = inp('Prix achat', 'float')
        self.i_sell = inp('Prix vente', 'float')
        self.i_qty = inp('Stock', 'int')
        self.add(self.i_name, self.i_buy, self.i_sell, self.i_qty)
        b = btn('Ajouter')
        b.bind(on_press=self.add_product)
        self.i_search = inp('Rechercher (nom ou code)')
        self.add(b, self.i_search)
        row = BoxLayout(spacing=8)
        for text, fn in [('Chercher', self.search), ('Supprimer', self.delete), ('Changer prix', self.change_price)]:
            x = btn(text, 16)
            x.bind(on_press=lambda w, f=fn: f())
            row.add_widget(x)
        self.result = Label(text=self.ptext())
        self.add(row, self.result)

    def add_product(self, x):
        vals = [self.i_name.text, self.i_buy.text, self.i_sell.text, self.i_qty.text]
        if '' in vals:
            self.result.text = 'Remplis tous les champs'
            return
        self.D['code'] += 1
        p = {'code': self.D['code'], 'name': vals[0], 'buy': float(vals[1]),
             'sell': float(vals[2]), 'qty': int(vals[3])}
        self.D['products'].append(p)
        self.save()
        self.result.text = self.ptext()

    def search(self):
        q = self.i_search.text.lower()
        found = [p for p in self.D['products'] if q in p['name'].lower() or q == str(p['code'])]
        self.result.text = self.ptext(found)

    def delete(self):
        q = self.i_search.text
        self.D['products'] = [p for p in self.D['products'] if str(p['code']) != q]
        self.save()
        self.result.text = self.ptext()

    def change_price(self):
        for p in self.D['products']:
            if str(p['code']) == self.i_search.text and self.i_sell.text:
                p['sell'] = float(self.i_sell.text)
        self.save()
        self.result.text = self.ptext()

    def vente(self):
        self.screen()
        self.i_code = inp('Code-barres', 'int')
        self.i_q = inp('Quantite', 'int')
        self.i_client = inp('Nom du client (credit)')
        self.add(self.i_code, self.i_q, self.i_client)
        for pay in ['Cash', 'Carte', 'Credit']:
            b = btn('Vendre: ' + pay)
            b.bind(on_press=lambda x, p=pay: self.sell(p))
            self.add(b)
        self.result = Label(text=self.ptext())
        self.add(self.result)

    def sell(self, pay):
        if not self.i_code.text or not self.i_q.text:
            self.result.text = 'Entre le code et la quantite'
            return
        for p in self.D['products']:
            if str(p['code']) == self.i_code.text:
                q = int(self.i_q.text)
                if q <= 0 or q > p['qty']:
                    self.result.text = 'Quantite invalide'
                    return
                p['qty'] -= q
                total = p['sell'] * q
                self.D['invoice'] += 1
                s = {'invoice': self.D['invoice'], 'date': str(date.today()),
                     'name': p['name'], 'qty': q, 'price': p['sell'], 'total': total,
                     'profit': (p['sell'] - p['buy']) * q, 'pay': pay,
                     'client': self.i_client.text}
                self.D['sales'].append(s)
                if pay == 'Credit':
                    for c in self.clients:
                        if c['name'].lower() == self.i_client.text.lower():
                            c['credit'] += total
                self.save()
                self.invoice_screen(s)
                return
        self.result.text = 'Code introuvable'

    def invoice_screen(self, s):
        self.screen()
        text = 'FACTURE N: ' + str(s['invoice']) + '\nDate: ' + s['date']
        text += '\n----------------------\nProduit: ' + s['name']
        text += '\nPrix: ' + str(s['price']) + ' DH\nQuantite: ' + str(s['qty'])
        text += '\n----------------------\nTOTAL: ' + str(s['total']) + ' DH'
        text += '\nPaiement: ' + s['pay']
        if s['client']:
            text += '\nClient: ' + s['client']
        text += '\n\nMerci de votre visite'
        b = btn('Nouvelle vente')
        b.bind(on_press=lambda x: self.vente())
        self.add(Label(text=text, font_size=24), b)

    def ctext(self):
        if not self.clients:
            return 'Aucun client'
        return '\n'.join(c['name'] + ' | ' + c['phone'] + ' | credit ' + str(c['credit']) + ' DH' for c in self.clients)

    def clients_screen(self):
        self.screen()
        self.i_client = inp('Nom du client')
        self.i_phone = inp('Telephone')
        self.i_amount = inp('Montant paye', 'float')
        self.add(self.i_client, self.i_phone, self.i_amount)
        b1 = btn('Ajouter client')
        b1.bind(on_press=self.add_client)
        b2 = btn('Payer le credit')
        b2.bind(on_press=self.pay_credit)
        self.result = Label(text=self.ctext())
        self.add(b1, b2, self.result)

    def add_client(self, x):
        if not self.i_client.text:
            self.result.text = 'Entre le nom'
            return
        self.clients.append({'name': self.i_client.text, 'phone': self.i_phone.text, 'credit': 0})
        self.save()
        self.result.text = self.ctext()

    def pay_credit(self, x):
        for c in self.clients:
            if c['name'].lower() == self.i_client.text.lower() and self.i_amount.text:
                c['credit'] = max(0, c['credit'] - float(self.i_amount.text))
        self.save()
        self.result.text = self.ctext()

    def rapports(self):
        self.screen()
        today = str(date.today())
        day = [s for s in self.D['sales'] if s.get('date') == today]
        low = [p['name'] for p in self.D['products'] if p['qty'] <= 5]
        text = 'AUJOURD HUI (' + today + ')'
        text += '\nVentes: ' + str(len(day))
        text += '\nTotal: ' + str(sum(s['total'] for s in day)) + ' DH'
        text += '\nProfit: ' + str(sum(s['profit'] for s in day)) + ' DH'
        text += '\n----------------------\nTOTAL GENERAL'
        text += '\nVentes: ' + str(len(self.D['sales']))
        text += '\nTotal: ' + str(sum(s['total'] for s in self.D['sales'])) + ' DH'
        text += '\nProfit: ' + str(sum(s['profit'] for s in self.D['sales'])) + ' DH'
        text += '\nCredit total: ' + str(sum(c['credit'] for c in self.clients)) + ' DH'
        text += '\nStock faible: ' + (', '.join(low) if low else 'aucun')
        self.add(Label(text=text, font_size=21))

Shop().run()