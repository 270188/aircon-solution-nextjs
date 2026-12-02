"""
Contabilidad mensual de AIRCONSOLUTION SERVICES SAC (MYPE Tributario) en un Excel editable.

Hojas:
  - «Cómo usar»: qué llenar cada mes y en qué orden.
  - «Ventas»: registro de ventas (facturas y boletas emitidas).
  - «Compras»: registro de compras (facturas de proveedores con IGV).
  - «Planilla»: 3 trabajadores; sueldo neto, aportes y costo para la empresa según el régimen laboral.
  - «Declaración»: resumen del mes elegido para el PDT 621 (IGV y pago a cuenta de renta) y el PLAME.
  - «Parámetros»: RMV, UIT, tasas. Se cambian una vez al año.
  - «Pasos SUNAT»: cómo presentar el 621, el PLAME y la declaración anual.

Uso:  python3 docs/contabilidad/generar_contabilidad.py <salida.xlsx> [--ejemplo]
      --ejemplo agrega una venta de ejemplo en la primera fila.
"""
import datetime as dt
import sys

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

out = sys.argv[1]
EJEMPLO = "--ejemplo" in sys.argv

NAVY, BLUE, ORANGE, GREEN, RED, MUTED, LINE, SOFT, INPUT = "0D1B2E", "1E88E5", "F5821F", "1E8F55", "D23C3C", "5D6B7A", "D9E0EA", "EEF4FB", "FFF8E6"
F = "Calibri"
thin = Side(style="thin", color=LINE)
MONEY = '"S/ "#,##0.00'
PCT = "0.00%"
N = 300  # filas por registro


def fill(c):
    return PatternFill("solid", start_color=c, end_color=c)


def font(size=10, bold=False, color="1D2733", italic=False):
    return Font(name=F, size=size, bold=bold, color=color, italic=italic)


def titulo(ws, texto, ultima, sub=None):
    ws.merge_cells(f"A1:{ultima}1")
    ws["A1"] = texto
    ws["A1"].font = font(15, True, "FFFFFF")
    ws["A1"].alignment = Alignment(vertical="center", indent=1)
    ws.row_dimensions[1].height = 32
    for i in range(1, ws[f"{ultima}1"].column + 1):
        ws.cell(1, i).fill = fill(NAVY)
        ws.cell(2, i).fill = fill(ORANGE)
    ws.row_dimensions[2].height = 4
    if sub:
        ws.merge_cells(f"A3:{ultima}3")
        ws["A3"] = sub
        ws["A3"].font = font(9.5, color=MUTED)
        ws["A3"].alignment = Alignment(wrap_text=True, vertical="center", indent=1)
        ws.row_dimensions[3].height = 32


def encabezado(ws, fila, cols):
    for col, (texto, ancho) in cols.items():
        ws.column_dimensions[col].width = ancho
        c = ws[f"{col}{fila}"]
        c.value = texto
        c.font = font(9.5, True, "FFFFFF")
        c.fill = fill(NAVY)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[fila].height = 32


def entrada(c):
    """Celda que llena la usuaria."""
    c.fill = fill(INPUT)
    c.border = Border(bottom=thin, top=thin, left=thin, right=thin)


wb = Workbook()

# ================= Parámetros =================
pa = wb.active
pa.title = "Parámetros"
titulo(pa, "PARÁMETROS (REVÍSALOS CADA ENERO)", "C",
       "Las celdas amarillas se pueden cambiar. Verifica los montos vigentes en gob.pe (RMV) y sunat.gob.pe (UIT) al inicio de cada año.")
pa.column_dimensions["A"].width = 46
pa.column_dimensions["B"].width = 16
pa.column_dimensions["C"].width = 70
PARAMS = [
    ("Remuneración mínima vital (RMV)", 1130, MONEY, "Sueldo mínimo. Verifica si cambió este año."),
    ("UIT del año", 5350, MONEY, "Unidad Impositiva Tributaria. Verifica el valor de este año."),
    ("IGV", 0.18, PCT, "16 % IGV + 2 % IPM."),
    ("Pago a cuenta de renta MYPE Tributario", 0.01, PCT, "1 % de los ingresos netos del mes si tus ingresos del año no pasan 300 UIT."),
    ("Asignación familiar (% de la RMV)", 0.10, PCT, "Solo para trabajadores con hijos menores de 18 años (o estudiando, hasta 24)."),
    ("ONP", 0.13, PCT, "Descuento al trabajador afiliado a la ONP."),
    ("EsSalud (lo paga la empresa)", 0.09, PCT, "Aporte del empleador sobre la remuneración. Mínimo sobre la RMV."),
    ("SIS microempresa (S/ por trabajador)", 15, MONEY, "Solo si estás inscrita en el REMYPE como MICROEMPRESA y eliges el SIS en lugar de EsSalud."),
    ("Bonificación extraordinaria (sobre gratificación)", 0.09, PCT, "Se paga junto con la gratificación (julio y diciembre)."),
    ("Detracción servicios (mantenimiento y reparación)", 0.12, PCT, "La deposita tu cliente en tu cuenta del Banco de la Nación cuando la factura pasa S/ 700."),
    ("Renta anual: tasa hasta 15 UIT de utilidad", 0.10, PCT, "MYPE Tributario."),
    ("Renta anual: tasa por el exceso de 15 UIT", 0.295, PCT, "MYPE Tributario."),
]
P = {}
for i, (nombre, valor, fmt, nota) in enumerate(PARAMS, 5):
    pa[f"A{i}"], pa[f"B{i}"], pa[f"C{i}"] = nombre, valor, nota
    pa[f"B{i}"].number_format = fmt
    entrada(pa[f"B{i}"])
    pa[f"A{i}"].font = font(10, True, NAVY)
    pa[f"C{i}"].font = font(9.5, color=MUTED)
    pa[f"C{i}"].alignment = Alignment(wrap_text=True, vertical="center")
    pa.row_dimensions[i].height = 30
    P[nombre] = f"Parámetros!$B${i}"
RMV, UIT, IGV = P["Remuneración mínima vital (RMV)"], P["UIT del año"], P["IGV"]

# ================= Ventas =================
ve = wb.create_sheet("Ventas", 0)
titulo(ve, "REGISTRO DE VENTAS · AIRCONSOLUTION SERVICES SAC · RUC 20616633733", "M",
       "Anota cada factura o boleta que emites. Llena las columnas amarillas; el IGV y el total salen solos. "
       "Si un comprobante se anula, pon «Anulada» en Estado y no suma.")
VCOLS = {"A": ("FECHA", 11), "B": ("TIPO", 10), "C": ("SERIE", 8), "D": ("NÚMERO", 9), "E": ("CLIENTE", 30),
         "F": ("RUC / DNI", 13), "G": ("BASE IMPONIBLE", 14), "H": ("EXONERADO / NO GRAVADO", 13), "I": ("IGV", 12),
         "J": ("TOTAL", 13), "K": ("¿DETRACCIÓN?", 11), "L": ("DETRACCIÓN 12 %", 13), "M": ("ESTADO", 11)}
encabezado(ve, 5, VCOLS)
ve.freeze_panes = "A6"
dv_tipo_v = DataValidation(type="list", formula1='"Factura,Boleta,Nota de crédito"', allow_blank=True)
dv_si = DataValidation(type="list", formula1='"Sí,No"', allow_blank=True)
dv_est = DataValidation(type="list", formula1='"Emitida,Anulada"', allow_blank=True)
for d in (dv_tipo_v, dv_si, dv_est):
    ve.add_data_validation(d)
V1, VN = 6, 6 + N - 1
dv_tipo_v.add(f"B{V1}:B{VN}")
dv_si.add(f"K{V1}:K{VN}")
dv_est.add(f"M{V1}:M{VN}")
for r in range(V1, VN + 1):
    for c in "ABCDEFGHKM":
        entrada(ve[f"{c}{r}"])
    ve[f"A{r}"].number_format = "dd/mm/yyyy"
    for c in "GHIJL":
        ve[f"{c}{r}"].number_format = MONEY
    # Nota de crédito resta: se escribe con montos positivos y aquí se vuelve negativo en los totales del resumen.
    ve[f"I{r}"] = f'=IF(G{r}="","",ROUND(G{r}*{IGV},2))'
    ve[f"J{r}"] = f'=IF(G{r}&H{r}="","",N(G{r})+N(H{r})+N(I{r}))'
    ve[f"L{r}"] = f'=IF(AND(K{r}="Sí",N(J{r})>700),ROUND(J{r}*{P["Detracción servicios (mantenimiento y reparación)"]},0),"")'
    for c in "IJL":
        ve[f"{c}{r}"].border = Border(bottom=thin)
ve.conditional_formatting.add(f"A{V1}:M{VN}", FormulaRule(formula=[f'$M{V1}="Anulada"'], font=Font(color="9AA5B1", strike=True)))
if EJEMPLO:
    ve["A6"], ve["B6"], ve["C6"], ve["D6"] = dt.date(2026, 11, 23), "Factura", "E001", 3
    ve["E6"], ve["F6"], ve["G6"], ve["K6"], ve["M6"] = "CLIENTE DE EJEMPLO S.A.C.", "20000000000", 500, "No", "Emitida"

# ================= Compras =================
co = wb.create_sheet("Compras", 1)
titulo(co, "REGISTRO DE COMPRAS · AIRCONSOLUTION SERVICES SAC", "K",
       "Anota cada FACTURA de compra a nombre de la empresa (RUC 20616633733): materiales, equipos, herramientas, combustible, "
       "alquiler, internet, contador. Solo las facturas dan crédito fiscal (IGV que se descuenta). Las boletas no.")
CCOLS = {"A": ("FECHA", 11), "B": ("TIPO", 10), "C": ("SERIE", 8), "D": ("NÚMERO", 9), "E": ("PROVEEDOR", 30),
         "F": ("RUC", 13), "G": ("DETALLE", 26), "H": ("BASE IMPONIBLE", 14), "I": ("IGV", 12), "J": ("TOTAL", 13),
         "K": ("¿VA AL CRÉDITO FISCAL?", 12)}
encabezado(co, 5, CCOLS)
co.freeze_panes = "A6"
dv_tipo_c = DataValidation(type="list", formula1='"Factura,Boleta,Recibo por honorarios,Ticket"', allow_blank=True)
co.add_data_validation(dv_tipo_c)
dv_si_c = DataValidation(type="list", formula1='"Sí,No"', allow_blank=True)
co.add_data_validation(dv_si_c)
C1, CN = 6, 6 + N - 1
dv_tipo_c.add(f"B{C1}:B{CN}")
dv_si_c.add(f"K{C1}:K{CN}")
for r in range(C1, CN + 1):
    for c in "ABCDEFGHI":
        entrada(co[f"{c}{r}"])
    co[f"A{r}"].number_format = "dd/mm/yyyy"
    for c in "HIJ":
        co[f"{c}{r}"].number_format = MONEY
    # El IGV se escribe tal como sale en la factura del proveedor (a veces no es exacto al 18 %).
    co[f"J{r}"] = f'=IF(H{r}&I{r}="","",N(H{r})+N(I{r}))'
    co[f"K{r}"] = f'=IF(B{r}="","",IF(AND(B{r}="Factura",N(I{r})>0),"Sí","No"))'
    for c in "JK":
        co[f"{c}{r}"].border = Border(bottom=thin)

# ================= Planilla =================
pl = wb.create_sheet("Planilla", 2)
titulo(pl, "PLANILLA DEL MES · 3 TRABAJADORES", "C",
       "Llena los datos amarillos de cada trabajador. Elige tu régimen laboral: si NO estás inscrita en el REMYPE, es «General».")
pl.column_dimensions["A"].width = 44
for c in "BCDE":
    pl.column_dimensions[c].width = 20
pl["A5"], pl["B5"] = "Régimen laboral de la empresa", "General"
entrada(pl["B5"])
pl["A5"].font = font(10.5, True, NAVY)
dv_reg = DataValidation(type="list", formula1='"General,Pequeña empresa (REMYPE),Microempresa (REMYPE)"', allow_blank=False)
pl.add_data_validation(dv_reg)
dv_reg.add("B5")
pl.merge_cells("B5:D5")
pl["A6"] = "General: CTS y gratificación completas, 30 días de vacaciones. Pequeña: mitad de CTS y de gratificación, 15 días. Micro: sin CTS ni gratificación, 15 días."
pl["A6"].font = font(9, color=MUTED, italic=True)
pl.merge_cells("A6:E6")
REG = "$B$5"
pl["A8"] = "CONCEPTO"
for i, c in enumerate("BCD", 1):
    pl[f"{c}8"] = f"TRABAJADOR {i}"
pl["E8"] = "TOTAL"
for c in "ABCDE":
    pl[f"{c}8"].font = font(9.5, True, "FFFFFF")
    pl[f"{c}8"].fill = fill(NAVY)
    pl[f"{c}8"].alignment = Alignment(horizontal="center")

filas = [
    # (etiqueta, valor o fórmula por columna con {c}, formato, es_entrada, suma_total)
    ("Nombre", "", None, True, False),
    ("DNI", "", None, True, False),
    ("Cargo", "Técnico", None, True, False),
    ("Sueldo básico", f"={RMV}", MONEY, True, True),
    ("¿Tiene hijos? (asignación familiar)", "No", None, True, False),
    ("Sistema de pensiones", "ONP", None, True, False),
    ("Descuento AFP (% total: aporte + prima + comisión)", 0.1137, PCT, True, False),
    ("— INGRESOS —", None, None, False, False),
    ("Asignación familiar", '=IF({c}13="Sí",ROUND({rmv}*{af},2),0)', MONEY, False, True),
    ("Remuneración bruta", "={c}12+{c}17", MONEY, False, True),
    ("— DESCUENTOS AL TRABAJADOR —", None, None, False, False),
    ("ONP 13 %", '=IF({c}14="ONP",ROUND({c}18*{onp},2),0)', MONEY, False, True),
    ("AFP", '=IF({c}14="AFP",ROUND({c}18*{c}15,2),0)', MONEY, False, True),
    ("SUELDO NETO A PAGAR", "={c}18-{c}20-{c}21", MONEY, False, True),
    ("— APORTES DE LA EMPRESA —", None, None, False, False),
    ("EsSalud 9 % (o SIS si eres microempresa)", '=IF({reg}="Microempresa (REMYPE)",{sis},ROUND(MAX({c}18,{rmv})*{ess},2))', MONEY, False, True),
    ("— PROVISIONES DEL MES (para pagar después) —", None, None, False, False),
    ("Gratificación (julio y diciembre)", '=ROUND({c}18/6*IF({reg}="General",1,IF({reg}="Pequeña empresa (REMYPE)",0.5,0)),2)', MONEY, False, True),
    ("Bonificación extraordinaria 9 %", "=ROUND({c}26*{bon},2)", MONEY, False, True),
    ("CTS (mayo y noviembre)", '=ROUND(({c}18+{c}26/6)/12*IF({reg}="General",1,IF({reg}="Pequeña empresa (REMYPE)",0.5,0)),2)', MONEY, False, True),
    ("Vacaciones", '=ROUND({c}18/IF({reg}="General",12,24),2)', MONEY, False, True),
    ("COSTO TOTAL DEL MES PARA LA EMPRESA", "={c}18+{c}24+{c}26+{c}27+{c}28+{c}29", MONEY, False, True),
]
subs = dict(rmv=RMV, af=P["Asignación familiar (% de la RMV)"], onp=P["ONP"], reg=REG, sis=P["SIS microempresa (S/ por trabajador)"],
            ess=P["EsSalud (lo paga la empresa)"], bon=P["Bonificación extraordinaria (sobre gratificación)"])
dv_sn = DataValidation(type="list", formula1='"Sí,No"', allow_blank=False)
dv_pen = DataValidation(type="list", formula1='"ONP,AFP"', allow_blank=False)
pl.add_data_validation(dv_sn)
pl.add_data_validation(dv_pen)
for i, (etq, val, fmt, es_in, suma) in enumerate(filas, 9):
    pl[f"A{i}"] = etq
    seccion = val is None
    pl[f"A{i}"].font = font(9.5, True, BLUE) if seccion else font(10, etq.isupper(), NAVY if etq.isupper() else "1D2733")
    for c in "BCD":
        if seccion:
            continue
        cell = pl[f"{c}{i}"]
        cell.value = val.format(c=c, **subs) if isinstance(val, str) else val
        if fmt:
            cell.number_format = fmt
        if es_in:
            entrada(cell)
        else:
            cell.border = Border(bottom=thin)
        if etq.isupper():
            cell.font = font(10.5, True, NAVY)
    if suma:
        pl[f"E{i}"] = f"=SUM(B{i}:D{i})"
        pl[f"E{i}"].number_format = MONEY
        pl[f"E{i}"].font = font(10.5, True, NAVY)
    if etq.isupper():
        for c in "ABCDE":
            pl[f"{c}{i}"].fill = fill(SOFT)
dv_sn.add("B13:D13")
dv_pen.add("B14:D14")
pl["A31"] = ("Recuerda: registra a cada trabajador en el T-Registro de SUNAT el mismo día que empieza a trabajar, "
             "y entrega su boleta de pago cada mes. Los montos de AFP cambian según la AFP: revisa el porcentaje en su web.")
pl["A31"].font = font(9, color=MUTED, italic=True)
pl["A31"].alignment = Alignment(wrap_text=True)
pl.merge_cells("A31:E31")
pl.row_dimensions[31].height = 30

# ================= Declaración =================
de = wb.create_sheet("Declaración", 3)
titulo(de, "DECLARACIÓN DEL MES · PDT 621 Y PLAME", "C",
       "Pon el primer día del mes que vas a declarar (por ejemplo 01/11/2026 para noviembre). Todo se calcula solo con tus registros.")
de.column_dimensions["A"].width = 52
de.column_dimensions["B"].width = 18
de.column_dimensions["C"].width = 62
de["A5"], de["B5"] = "Mes a declarar (primer día del mes)", dt.date(2026, 11, 1)
de["B5"].number_format = "mmmm yyyy"
entrada(de["B5"])
de["A6"], de["B6"] = "Saldo a favor de IGV del mes anterior", 0
de["B6"].number_format = MONEY
entrada(de["B6"])
de["A7"], de["B7"] = "Ingresos acumulados del año (incluido este mes)", None
de["A8"], de["B8"] = "Percepciones / retenciones de IGV que te hicieron", 0
de["B8"].number_format = MONEY
entrada(de["B8"])
for r in (5, 6, 7, 8):
    de[f"A{r}"].font = font(10, True, NAVY)
INI, FIN = "$B$5", "EOMONTH($B$5,0)"
rv = f"Ventas!$A${V1}:$A${VN}"
est = f"Ventas!$M${V1}:$M${VN}"
tipo = f"Ventas!$B${V1}:$B${VN}"


def suma_ventas(col):
    rng = f"Ventas!${col}${V1}:${col}${VN}"
    base = f'SUMIFS({rng},{rv},">="&{INI},{rv},"<="&{FIN},{est},"<>Anulada",{tipo},"<>Nota de crédito")'
    nc = f'SUMIFS({rng},{rv},">="&{INI},{rv},"<="&{FIN},{est},"<>Anulada",{tipo},"Nota de crédito")'
    return f"{base}-{nc}"


rc = f"Compras!$A${C1}:$A${CN}"
cf = f"Compras!$K${C1}:$K${CN}"


def suma_compras(col):
    return f'SUMIFS(Compras!${col}${C1}:${col}${CN},{rc},">="&{INI},{rc},"<="&{FIN},{cf},"Sí")'


de["B7"] = (f'=SUMIFS(Ventas!$G${V1}:$G${VN},{rv},">="&DATE(YEAR($B$5),1,1),{rv},"<="&{FIN},{est},"<>Anulada")'
            f'+SUMIFS(Ventas!$H${V1}:$H${VN},{rv},">="&DATE(YEAR($B$5),1,1),{rv},"<="&{FIN},{est},"<>Anulada")')
de["B7"].number_format = MONEY
lineas = [
    ("IGV — VENTAS", None, None),
    ("Ventas gravadas (base imponible)", "=" + suma_ventas("G"), "Casilla 100 del 621."),
    ("Ventas exoneradas / no gravadas", "=" + suma_ventas("H"), "Casilla 105 / 109 si corresponde."),
    ("IGV de tus ventas (débito fiscal)", "=" + suma_ventas("I"), "Casilla 101."),
    ("IGV — COMPRAS", None, None),
    ("Compras gravadas con factura (base)", "=" + suma_compras("H"), "Casilla 107."),
    ("IGV de tus compras (crédito fiscal)", "=" + suma_compras("I"), "Casilla 108."),
    ("RESULTADO DEL IGV", None, None),
    ("IGV del mes (débito − crédito)", "=B13-B16", ""),
    ("Menos saldo a favor del mes anterior y percepciones", "=$B$6+$B$8", ""),
    ("IGV A PAGAR", "=MAX(0,ROUND(B18-B19,0))", "Se paga redondeado, sin decimales."),
    ("SALDO A FAVOR PARA EL PRÓXIMO MES", "=MAX(0,B19-B18)", "Anótalo el próximo mes en «Saldo a favor del mes anterior»."),
    ("RENTA — PAGO A CUENTA", None, None),
    ("Ingresos netos del mes", "=B11+B12", "Casilla 301."),
    ("Tasa del pago a cuenta", f'=IF($B$7<=300*{UIT},{P["Pago a cuenta de renta MYPE Tributario"]},"Pasaste 300 UIT: usa coeficiente o 1.5 %")', "1 % mientras tus ingresos del año no pasen 300 UIT."),
    ("PAGO A CUENTA DE RENTA A PAGAR", '=IF(ISNUMBER(B24),ROUND(B23*B24,0),"Consulta a un contador")', "Casilla 312."),
    ("TOTAL A PAGAR EN EL 621", '=B20+IF(ISNUMBER(B25),B25,0)', "Lo puedes pagar con tu saldo de detracciones del Banco de la Nación."),
    ("PLAME (PLANILLA)", None, None),
    ("EsSalud a pagar (empresa)", "=Planilla!E24", "Se declara en el PLAME. Si eres microempresa con SIS, se paga aparte."),
    ("ONP a pagar (retenido a trabajadores)", "=Planilla!E20", "Se declara en el PLAME. La AFP se paga en AFPnet."),
    ("AFP a pagar en AFPnet", "=Planilla!E21", "Se paga en afpnet.com.pe, no en SUNAT."),
    ("TOTAL A PAGAR EN EL PLAME", "=B28+B29", ""),
    ("DETRACCIONES", None, None),
    ("Detracciones que te depositaron este mes (estimado)", f'=SUMIFS(Ventas!$L${V1}:$L${VN},{rv},">="&{INI},{rv},"<="&{FIN},{est},"<>Anulada")',
     "Revisa tu cuenta del Banco de la Nación. Ese dinero sirve para pagar tus impuestos."),
]
for i, (etq, f_, nota) in enumerate(lineas, 10):
    de[f"A{i}"] = etq
    if f_ is None:
        for c in "ABC":
            de[f"{c}{i}"].fill = fill(NAVY)
        de[f"A{i}"].font = font(9.5, True, "FFFFFF")
        continue
    de[f"B{i}"] = f_
    de[f"B{i}"].number_format = PCT if "Tasa" in etq else MONEY
    de[f"C{i}"] = nota
    de[f"C{i}"].font = font(9, color=MUTED)
    grande = etq.isupper()
    de[f"A{i}"].font = font(10.5 if grande else 10, grande, NAVY if grande else "1D2733")
    de[f"B{i}"].font = font(11 if grande else 10, grande, ORANGE if "PAGAR" in etq else NAVY)
    for c in "ABC":
        de[f"{c}{i}"].border = Border(bottom=thin)
        if grande:
            de[f"{c}{i}"].fill = fill("FFF4E5")

# ================= Pasos SUNAT =================
ps = wb.create_sheet("Pasos SUNAT")
titulo(ps, "CÓMO DECLARAR CADA MES Y CADA AÑO", "B")
ps.column_dimensions["A"].width = 6
ps.column_dimensions["B"].width = 120
pasos = [
    ("", "CADA MES (antes de la fecha de vencimiento según el último dígito de tu RUC: 3)"),
    ("1", "Revisa el cronograma de vencimientos en sunat.gob.pe (busca «cronograma de obligaciones mensuales» del año). Tu RUC termina en 3."),
    ("2", "Completa las hojas «Ventas» y «Compras» con todos los comprobantes del mes. En la hoja «Declaración» pon el mes."),
    ("3", "Entra a SUNAT Operaciones en Línea con tu Clave SOL → SIRE: acepta la propuesta del Registro de Ventas y del Registro de Compras. Compara con tu Excel."),
    ("4", "Entra a «Declaraciones y Pagos» → «Declara Fácil 621 IGV-Renta mensual». Copia los montos de la hoja «Declaración» en las casillas indicadas y paga."),
    ("5", "PLAME: entra a «Declaraciones y Pagos» → «PDT PLAME», carga a tus 3 trabajadores, sus días y sueldos. Paga EsSalud y ONP. Si alguno está en AFP, paga en afpnet.com.pe."),
    ("6", "Entrega a cada trabajador su boleta de pago firmada y guarda una copia."),
    ("7", "Guarda en una carpeta del mes: tus facturas, boletas, constancias de pago y este Excel."),
    ("", ""),
    ("", "FECHAS DE PAGOS A TRABAJADORES (régimen general; en pequeña empresa son la mitad; en microempresa no hay)"),
    ("•", "Gratificaciones: hasta el 15 de julio y el 15 de diciembre (más la bonificación extraordinaria del 9 %)."),
    ("•", "CTS: depósito en el banco del trabajador hasta el 15 de mayo y el 15 de noviembre."),
    ("", ""),
    ("", "CADA AÑO (marzo–abril)"),
    ("1", "Declaración anual de Renta (Formulario Virtual 710) del año anterior. En MYPE Tributario pagas 10 % de la utilidad hasta 15 UIT y 29.5 % por el exceso; se descuentan los pagos a cuenta que hiciste cada mes."),
    ("2", "Una SAC necesita un contador colegiado para preparar y firmar el balance y la declaración anual. Llévale este Excel completo y tus registros: le tomará menos tiempo."),
    ("", ""),
    ("", "LIBROS QUE DEBES LLEVAR (MYPE Tributario con ingresos hasta 300 UIT)"),
    ("•", "Registro de Ventas e Ingresos y Registro de Compras: electrónicos en el SIRE de SUNAT."),
    ("•", "Libro Diario de formato simplificado. Si tus ingresos pasan 300 UIT, la contabilidad es completa: consulta a un contador."),
    ("", ""),
    ("⚠️", "Nunca compartas tu Clave SOL por WhatsApp ni con personas que no sean de tu confianza."),
]
for i, (n, t) in enumerate(pasos, 4):
    ps[f"A{i}"], ps[f"B{i}"] = n, t
    cab = n == "" and t != ""
    ps[f"A{i}"].font = font(12, True, ORANGE)
    ps[f"A{i}"].alignment = Alignment(horizontal="center", vertical="top")
    ps[f"B{i}"].font = font(11, True, NAVY) if cab else font(10.5)
    ps[f"B{i}"].alignment = Alignment(wrap_text=True, vertical="top")
    ps.row_dimensions[i].height = 22 if cab or not t else 34

# ================= Cómo usar =================
cu = wb.create_sheet("Cómo usar", 0)
titulo(cu, "CONTABILIDAD MENSUAL · AIRCONSOLUTION SERVICES SAC (MYPE TRIBUTARIO)", "B")
cu.column_dimensions["A"].width = 6
cu.column_dimensions["B"].width = 115
guia = [
    ("1", "VENTAS: cada vez que emites una factura o boleta, anótala (fecha, número, cliente, base). El IGV y el total salen solos."),
    ("2", "COMPRAS: anota cada factura de compra a nombre de la empresa. Pide SIEMPRE factura con tu RUC 20616633733: así pagas menos IGV."),
    ("3", "PLANILLA: llena una vez los datos de tus 3 trabajadores y tu régimen laboral. Cada mes revisa si algo cambió."),
    ("4", "DECLARACIÓN: pon el mes que vas a declarar. Ahí ves el IGV, el pago a cuenta de renta y lo del PLAME, con las casillas del formulario."),
    ("5", "PASOS SUNAT: sigue los pasos para presentar el 621 y el PLAME con tu Clave SOL."),
    ("", ""),
    ("💡", "Las celdas AMARILLAS son las que llenas tú. Las demás se calculan solas: no las borres."),
    ("💡", "Usa un solo archivo para todo el año: el resumen filtra por el mes que eliges."),
    ("⚠️", "Este Excel es una ayuda para ordenarte. Antes de presentar la declaración anual, que la revise un contador colegiado."),
]
for i, (n, t) in enumerate(guia, 4):
    cu[f"A{i}"], cu[f"B{i}"] = n, t
    cu[f"A{i}"].font = font(14, True, ORANGE)
    cu[f"A{i}"].alignment = Alignment(horizontal="center", vertical="center")
    cu[f"B{i}"].font = font(11)
    cu[f"B{i}"].alignment = Alignment(wrap_text=True, vertical="center")
    cu.row_dimensions[i].height = 34 if t else 10

for ws in wb.worksheets:
    ws.sheet_view.showGridLines = False
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
wb.active = 0
wb.save(out)
print("ok", out)
