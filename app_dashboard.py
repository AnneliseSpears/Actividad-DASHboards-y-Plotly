# Dashboard: Estadisticas globales de YouTube 2023
# Integrantes: Annelise Eleanor Spears y Maria Illoldi
#

#   pip install dash plotly pandas
#   python app_dashboard.py


import pandas as pd
import numpy as np
import colorsys
import plotly.express as px
import plotly.graph_objects as go

from dash import Dash, html, dcc, Input, Output

# ======================================================== datos
RUTA = 'Global YouTube Statistics.csv'

df = pd.read_csv(RUTA, encoding='latin-1')

# nombres de columnas en español
df = df.rename(columns={'Youtuber': 'canal', 'subscribers': 'suscriptores', 'video views': 'vistas',
                        'category': 'categoria', 'uploads': 'videos', 'Country of origin': 'pais',
                        'channel_type': 'tipo_canal', 'video_views_for_the_last_30_days': 'vistas_30_dias',
                        'highest_yearly_earnings': 'ganancia_anual_max',
                        'subscribers_for_last_30_days': 'suscriptores_30_dias', 'created_year': 'anio_creacion'})

# limpieza: nombres con caracteres ilegibles, canales sin vistas o sin videos
df['canal'] = df['canal'].str.encode('ascii', 'ignore').str.decode('ascii').str.strip()
df.loc[df['canal'] == '', 'canal'] = 'Sin nombre legible'
df = df[(df['vistas'] > 0) & (df['videos'] > 0) & df['suscriptores'].notna()].copy()

# variables nuevas en unidades faciles de leer
df['suscriptores_m'] = df['suscriptores'] / 1e6
df['vistas_mm'] = df['vistas'] / 1e9
df['vistas_por_video_m'] = df['vistas'] / df['videos'] / 1e6
df['ganancia_max_m'] = df['ganancia_anual_max'] / 1e6
df['rango_suscriptores'] = pd.cut(df['suscriptores_m'], [12, 20, 50, 300],
                                  labels=['12 a 20 M', '20 a 50 M', 'Mas de 50 M'])

# ======================================================== colores
YT_ROJO = '#FF0000'        # rojo de YouTube, color principal
YT_NEGRO = '#282828'       # casi negro de YouTube, titulos y texto
YT_GRIS_TEXTO = '#606060'  # texto secundario y ejes
YT_GRIS = '#AAAAAA'        # detalles y lineas de referencia
YT_GRIS_CLARO = '#E5E5E5'  # cuadricula y categorias de fondo
YT_GRIS_FONDO = '#F2F2F2'  # fondo alterno
YT_BLANCO = '#FFFFFF'      # fondo principal

def hex_to_rgb(hex_color):
    hex_color = hex_color.lstrip('#')
    r = int(hex_color[0:2], 16) / 255
    g = int(hex_color[2:4], 16) / 255
    b = int(hex_color[4:6], 16) / 255
    return r, g, b

def rgb_to_hex(r, g, b):
    return '#{:02X}{:02X}{:02X}'.format(int(r*255), int(g*255), int(b*255))

def hex_to_hsv(hex_color):
    r, g, b = hex_to_rgb(hex_color)
    return colorsys.rgb_to_hsv(r, g, b)

def hsv_to_hex(h, s, v):
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return rgb_to_hex(r, g, b)

def rotar_tono(hex_color, grados):
    h, s, v = hex_to_hsv(hex_color)
    h_nuevo = (h + grados / 360) % 1.0
    return hsv_to_hex(h_nuevo, s, v)

def luminancia(hex_color):
    def canal(c):
        return c/12.92 if c <= 0.03928 else ((c + 0.055)/1.055) ** 2.4
    r, g, b = (canal(x) for x in hex_to_rgb(hex_color))
    return 0.2126*r + 0.7152*g + 0.0722*b

def contraste(c1, c2):
    l1, l2 = sorted([luminancia(c1), luminancia(c2)], reverse=True)
    return round((l1 + 0.05) / (l2 + 0.05), 2)

def wcag(ratio):
    if ratio >= 4.5: return 'PASA texto normal'
    if ratio >= 3:   return 'Solo texto grande o graficos'
    return 'NO PASA'

def ajustar_contraste(hex_color, minimo=3.0, fondo=YT_BLANCO):
    # baja el brillo (V) hasta que el color tenga el contraste minimo contra el fondo
    h, s, v = hex_to_hsv(hex_color)
    color = hex_color
    while contraste(color, fondo) < minimo and v > 0.05:
        v -= 0.01
        color = hsv_to_hex(h, s, v)
    return color

def monocromatico(hex_color, n):
    # de un tono muy claro a uno muy oscuro con el mismo Hue
    h, s, v = hex_to_hsv(hex_color)
    tonos = []
    for f in np.linspace(0, 1, n):
        if f < 0.6:
            k = 0.2 + f / 0.6 * 0.8
            tonos.append(hsv_to_hex(h, s * k, 1 - (1 - v) * k))
        else:
            tonos.append(hsv_to_hex(h, s, v * (1 - (f - 0.6) / 0.4 * 0.6)))
    return tonos

MONO = monocromatico(YT_ROJO, 7)
COMPLEMENTARIO = [YT_ROJO, ajustar_contraste(rotar_tono(YT_ROJO, 180))]
TRIADICO = [YT_ROJO, ajustar_contraste(rotar_tono(YT_ROJO, 120)), ajustar_contraste(rotar_tono(YT_ROJO, 240))]
ANALOGO = [ajustar_contraste(rotar_tono(YT_ROJO, 30)), YT_ROJO, ajustar_contraste(rotar_tono(YT_ROJO, -30))]
COMP_DIVIDIDO = [YT_ROJO, ajustar_contraste(rotar_tono(YT_ROJO, 150)), ajustar_contraste(rotar_tono(YT_ROJO, 210))]
SECUENCIAL = [YT_GRIS_CLARO, MONO[1], YT_ROJO, MONO[5], MONO[6]]
TEAL = COMPLEMENTARIO[1]
TEAL_TONOS = monocromatico(TEAL, 7)
DIVERGENTE = [TEAL_TONOS[5], TEAL_TONOS[1], YT_GRIS_FONDO, MONO[1], MONO[4]]


# etiquetas legibles para los ejes y tooltips (labels=etiquetas)
etiquetas = {'canal': 'Canal', 'suscriptores_m': 'Suscriptores (millones)',
             'vistas_mm': 'Vistas totales (miles de millones)', 'categoria': 'Categoria',
             'videos': 'Videos subidos', 'pais': 'Pais', 'canales': 'Numero de canales',
             'vistas_por_video_m': 'Vistas por video (millones, escala log)',
             'rango_suscriptores': 'Rango de suscriptores', 'anio_creacion': 'Año de creacion',
             'ganancia_max_m': 'Ganancia anual maxima estimada (millones de USD, escala log)'}

# nombres cortos para la matriz de correlaciones
etiquetas_cortas = {'suscriptores_m': 'Suscriptores', 'vistas_mm': 'Vistas totales', 'videos': 'Videos',
                    'vistas_30_dias': 'Vistas 30 dias', 'ganancia_max_m': 'Ganancia max',
                    'suscriptores_30_dias': 'Suscriptores 30 dias', 'anio_creacion': 'Año de creacion'}

def estilo(fig, alto=520):
    # estilo comun: fondo blanco, texto casi negro de YouTube y cuadricula gris claro
    fig.update_layout(template='plotly_white', height=alto,
                      font=dict(family='Arial', size=13, color=YT_NEGRO),
                      title_font=dict(size=16, color=YT_NEGRO),
                      paper_bgcolor=YT_BLANCO, plot_bgcolor=YT_BLANCO)
    fig.update_xaxes(gridcolor=YT_GRIS_CLARO, color=YT_GRIS_TEXTO)
    fig.update_yaxes(gridcolor=YT_GRIS_CLARO, color=YT_GRIS_TEXTO)
    return fig

top3 = ['Entertainment', 'Music', 'People & Blogs']
colores_top3 = dict(zip(top3, TRIADICO))

# ======================================================== graficas (las mismas 10 del notebook)

def grafica_1():
    top_cat = df['categoria'].value_counts().head(10).reset_index()
    top_cat.columns = ['categoria', 'canales']
    top_cat = top_cat.sort_values('canales')

    fig = px.bar(top_cat, x='canales', y='categoria', orientation='h', text_auto=True,
                 color='canales', color_continuous_scale=MONO, labels=etiquetas,
                 title='Entertainment (225) y Music (197) reunen el 44% de los canales mas grandes')
    fig.add_annotation(x=16, y='Science & Technology', text='Ciencia y tecnologia: solo 16 canales',
                       showarrow=True, arrowcolor=YT_GRIS_TEXTO, ax=120, ay=0, font=dict(color=YT_GRIS_TEXTO))
    fig.update_layout(coloraxis_showscale=False)
    fig = estilo(fig)
    return fig


def grafica_2():
    mediana = df['suscriptores_m'].median()

    fig = px.histogram(df, x='suscriptores_m', nbins=45, marginal='rug', hover_name='canal',
                       color_discrete_sequence=[MONO[4]], labels=etiquetas,
                       title='El 76% de los canales tiene menos de 25 M de suscriptores y solo 7 superan los 100 M')
    fig.add_vline(x=mediana, line_dash='dash', line_color=YT_NEGRO,
                  annotation_text=f'Mediana: {mediana:.1f} M', annotation_position='top right', row=1, col=1)
    fig.add_annotation(x=245, y=1, xref='x', yref='y', text='T-Series: 245 M', showarrow=True,
                       arrowcolor=YT_GRIS_TEXTO, ax=0, ay=-40)
    fig.update_layout(yaxis_title='Numero de canales', bargap=0.05)
    fig = estilo(fig)
    return fig


def grafica_3():
    top3 = ['Entertainment', 'Music', 'People & Blogs']
    colores_top3 = dict(zip(top3, TRIADICO))
    d3 = df[df['categoria'].isin(top3)]

    fig = px.scatter(d3, x='suscriptores_m', y='vistas_mm', color='categoria', symbol='categoria',
                     color_discrete_map=colores_top3, category_orders={'categoria': top3},
                     log_x=True, log_y=True, hover_name='canal',
                     hover_data={'pais': True, 'videos': ':,'}, labels=etiquetas,
                     title='Mas suscriptores, mas vistas: Music logra 565 vistas por suscriptor y Entertainment 438')
    fig.update_traces(marker=dict(size=8, opacity=0.75, line=dict(width=0.5, color='white')))
    fig.update_xaxes(tickvals=[15, 20, 30, 50, 100, 200])
    fig.update_yaxes(tickvals=[0.001, 0.01, 0.1, 1, 10, 100])
    fig.add_annotation(x=np.log10(245), y=np.log10(228), text='T-Series', showarrow=True, ax=-50, ay=-25)
    fig.add_annotation(x=np.log10(166), y=np.log10(28.4), text='MrBeast', showarrow=True, ax=40, ay=35)
    fig = estilo(fig)
    return fig


def grafica_4():
    orden_rango = ['12 a 20 M', '20 a 50 M', 'Mas de 50 M']
    d4 = df[df['videos'] >= 10]
    medianas = d4.groupby('rango_suscriptores', observed=True)['vistas_por_video_m'].median()

    fig = px.box(d4, x='rango_suscriptores', y='vistas_por_video_m', color='rango_suscriptores',
                 points='all', log_y=True, hover_name='canal', color_discrete_sequence=ANALOGO,
                 category_orders={'rango_suscriptores': orden_rango}, labels=etiquetas,
                 title='Los canales de mas de 50 M logran 5.6 veces mas vistas por video que los de 12 a 20 M')
    for r in orden_rango:
        fig.add_annotation(x=r, y=1.0, xref='x', yref='paper', yanchor='bottom', showarrow=False,
                           text=f'Mediana: {medianas[r]:.1f} M', font=dict(color=YT_NEGRO))
    fig.update_yaxes(tickvals=[0.1, 1, 10, 100, 1000])
    fig.update_layout(showlegend=False)
    fig = estilo(fig)
    return fig


def grafica_5():
    por_pais = (df.dropna(subset=['pais'])
                  .groupby('pais', as_index=False)
                  .agg(canales=('canal', 'count'), suscriptores_m=('suscriptores_m', 'sum')))

    fig = px.choropleth(por_pais, locations='pais', locationmode='country names', color='canales',
                        hover_name='pais', hover_data={'pais': False, 'suscriptores_m': ':,.0f'},
                        color_continuous_scale=SECUENCIAL, range_color=[1, 70], labels=etiquetas,
                        title='Estados Unidos (308) e India (168) tienen el 55% de los canales; Mexico es quinto con 30')
    fig.update_geos(projection_type='natural earth', showcountries=True, countrycolor=YT_BLANCO)
    fig.update_layout(coloraxis_colorbar=dict(title='Canales'))
    fig = estilo(fig, alto=520)
    return fig


def grafica_6():
    top_paises = ['United States', 'India', 'Brazil']
    d6 = df[df['pais'].isin(top_paises)].dropna(subset=['categoria'])

    fig = px.treemap(d6, path=[px.Constant('Top 3 paises'), 'pais', 'categoria'], values='suscriptores_m',
                     color='pais', hover_data={'suscriptores_m': ':,.0f'},
                     color_discrete_map={'(?)': YT_GRIS_CLARO, 'United States': COMP_DIVIDIDO[0],
                                         'India': COMP_DIVIDIDO[1], 'Brazil': COMP_DIVIDIDO[2]},
                     labels=etiquetas,
                     title='En Estados Unidos, India y Brasil, Music y Entertainment suman casi la mitad de los suscriptores')
    fig.update_traces(textinfo='label+percent parent', marker=dict(line=dict(width=1, color='white')))
    fig = estilo(fig, alto=600)
    return fig


def grafica_7():
    d7 = df[df['categoria'].isin(['Entertainment', 'Music']) & df['anio_creacion'].between(2005, 2022)]
    por_anio = d7.groupby(['anio_creacion', 'categoria']).size().reset_index(name='canales')

    fig = px.line(por_anio, x='anio_creacion', y='canales', color='categoria', markers=True,
                  color_discrete_map={'Entertainment': COMPLEMENTARIO[0], 'Music': COMPLEMENTARIO[1]},
                  labels=etiquetas,
                  title='El 86% de los canales de Music se creo antes de 2015; Entertainment siguio creciendo hasta ese año')
    fig.add_annotation(x=2009, y=24, text='Pico de Music: 24 canales en 2009', showarrow=True, ax=0, ay=-35)
    fig.add_annotation(x=2015, y=24, text='Pico de Entertainment: 24 en 2015', showarrow=True, ax=30, ay=-35)
    fig.update_traces(line=dict(width=3))
    fig = estilo(fig)
    return fig


def grafica_8():
    subs_pais = df.dropna(subset=['pais']).groupby('pais')['suscriptores_m'].sum().sort_values(ascending=False)
    d8 = subs_pais.head(4).reset_index()
    d8.loc[len(d8)] = ['Otros paises', subs_pais.iloc[4:].sum()]

    # los colores siguen el orden de d8: Estados Unidos, India, Brasil, Reino Unido y Otros paises
    fig = px.pie(d8, names='pais', values='suscriptores_m', hole=0.45,
                 color_discrete_sequence=[YT_ROJO, MONO[2], MONO[1], MONO[0], YT_GRIS_CLARO], labels=etiquetas,
                 title='Estados Unidos e India suman el 59% de los suscriptores de los canales con pais')
    fig.update_traces(textinfo='label+percent', sort=False, marker=dict(line=dict(width=2, color='white')))
    fig.add_annotation(text=f'{subs_pais.sum():,.0f} M<br>suscriptores', x=0.5, y=0.5, showarrow=False,
                       font=dict(size=15, color=YT_NEGRO))
    fig.update_layout(showlegend=False)
    fig = estilo(fig)
    return fig


def grafica_9():
    d9 = df[df['categoria'].isin(top3) & (df['ganancia_max_m'] >= 0.01)]
    med9 = d9.groupby('categoria')['ganancia_max_m'].median()

    fig = px.ecdf(d9, x='ganancia_max_m', color='categoria', log_x=True, hover_name='canal',
                  color_discrete_map=colores_top3, category_orders={'categoria': top3}, labels=etiquetas,
                  title='Music tiene la ganancia anual mediana mas alta: 4.7 M USD contra 4.1 M de Entertainment')
    fig.add_hline(y=0.5, line_dash='dash', line_color=YT_GRIS,
                  annotation_text='Mitad de los canales', annotation_position='top left')
    fig.add_annotation(x=np.log10(med9['Music']), y=0.5, text=f"Music: {med9['Music']:.1f} M", showarrow=True,
                       ax=60, ay=40, font=dict(color=colores_top3['Music']))
    fig.add_annotation(x=np.log10(108.4), y=1, text='T-Series: 108.4 M', showarrow=True, ax=-40, ay=30)
    fig.update_traces(line=dict(width=3))
    fig.update_xaxes(tickvals=[0.01, 0.1, 1, 10, 100])
    fig.update_layout(yaxis_title='Proporcion de canales')
    fig = estilo(fig)
    return fig


def grafica_10():
    cols = ['suscriptores_m', 'vistas_mm', 'videos', 'vistas_30_dias', 'ganancia_max_m',
            'suscriptores_30_dias', 'anio_creacion']
    corr = df[cols].corr().rename(index=etiquetas_cortas, columns=etiquetas_cortas)

    fig = px.imshow(corr, text_auto='.2f', color_continuous_scale=DIVERGENTE, zmin=-1, zmax=1,
                    labels=dict(color='Correlacion'),
                    title='La ganancia estimada se mueve mas con las vistas del ultimo mes (0.68) que con los suscriptores (0.43)')
    fig = estilo(fig, alto=560)
    return fig


GRAFICAS = {'g1': grafica_1, 'g2': grafica_2, 'g3': grafica_3, 'g4': grafica_4, 'g5': grafica_5, 'g6': grafica_6, 'g7': grafica_7, 'g8': grafica_8, 'g9': grafica_9, 'g10': grafica_10}

DESCRIPCIONES = {
    'g1': ('**Esquema de color:** Monocromatico (secuencial de un solo tono). El numero de canales es una cantidad ordenada, asi que basta un solo tono de rojo que se oscurece mientras mas canales hay.\n\n'
            '**Que muestra:**\n\n- Las 10 categorias con mas canales dentro del top de 956 canales con datos completos.\n- El color se oscurece mientras mas canales tiene la categoria, para reforzar la longitud de la barra.\n- El tooltip muestra el numero exacto de canales.\n\n'
            '**Conclusion:**\n\n- Entertainment y Music dominan: juntas son 422 de 956 canales, el 44%.\n- People & Blogs y Gaming completan el grupo de arriba; despues el numero cae rapido.\n- Las categorias educativas y de ciencia casi no llegan al top: hay poco contenido de ese tipo entre los canales gigantes.'),
    'g2': ('**Esquema de color:** Monocromatico (rojo de YouTube con lineas en casi negro). Es una sola variable, asi que un solo color basta. La mediana va en casi negro para que resalte sobre las barras rojas.\n\n'
            '**Que muestra:**\n\n- Cuantos canales hay en cada rango de suscriptores.\n- El rug de arriba pone una marca por canal; al pasar el cursor se ve el nombre de cada uno.\n- La linea punteada marca la mediana.\n\n'
            '**Conclusion:**\n\n- La distribucion tiene una cola larga a la derecha: la mediana es de 17.7 M, pero hay canales de mas de 150 M.\n- El 76% de los canales tiene menos de 25 M y solo 7 pasan de 100 M.\n- Por eso en las siguientes graficas usamos escala logaritmica cuando aparecen suscriptores o vistas.'),
    'g3': ('**Esquema de color:** Triadico (rojo, verde y azul a 120 grados). Son tres categorias sin orden. El triadico las separa al maximo en la rueda de color. Como rojo y verde se confunden con daltonismo, cada categoria tambien tiene su propio simbolo.\n\n'
            '**Que muestra:**\n\n- Cada punto es un canal de las tres categorias mas grandes: suscriptores en X y vistas totales en Y.\n- Los dos ejes estan en escala logaritmica porque los valores van de 12 M a 245 M de suscriptores.\n- El tooltip da el nombre, el pais y los videos subidos de cada canal.\n\n'
            '**Conclusion:**\n\n- Hay una relacion positiva clara: a mas suscriptores, mas vistas.\n- Music queda arriba de las demas: su mediana es de 565 vistas por suscriptor, contra 438 de Entertainment y 356 de People & Blogs.\n- MrBeast tiene 166 M de suscriptores pero 8 veces menos vistas totales que T-Series: sube 741 videos contra mas de 20 mil.'),
    'g4': ('**Esquema de color:** Analogo (naranja, rojo y rosa a 30 grados). Los tres rangos estan ordenados y relacionados entre si, asi que usamos tonos vecinos del rojo en lugar de colores opuestos.\n\n'
            '**Que muestra:**\n\n- La distribucion de vistas promedio por video para tres rangos de suscriptores.\n- Cada punto es un canal; la caja marca mediana y cuartiles. El eje Y esta en escala logaritmica.\n- Arriba de cada caja anotamos su mediana.\n- Quitamos 58 canales con menos de 10 videos: son canales de artista donde el conteo de videos no es confiable (por ejemplo, 1 video con 30 mil millones de vistas).\n\n'
            '**Conclusion:**\n\n- La mediana sube de 4.9 M a 10.6 M y luego a 27.6 M de vistas por video.\n- Un canal grande no solo tiene mas videos vistos en total: cada video llega a mas gente.\n- Hay mucha dispersion dentro de cada rango: en el primero hay canales con 30 mil vistas por video y otros con mas de 700 M.'),
    'g5': ('**Esquema de color:** Secuencial (gris claro a rojo oscuro). Es una cantidad que va de pocos a muchos canales. La escala empieza en gris para que los paises con pocos canales no llamen la atencion.\n\n'
            '**Que muestra:**\n\n- Cuantos canales del top tiene cada pais (859 canales con pais registrado, 48 paises).\n- La escala de color se corta en 70 para que se distingan los paises medianos. Estados Unidos e India quedan en el tono mas oscuro.\n- El tooltip muestra el numero real de canales y la suma de suscriptores.\n\n'
            '**Conclusion:**\n\n- Estados Unidos e India concentran el 55% de los canales.\n- Les siguen Brasil (61), Reino Unido (44) y Mexico (30), que es el primer pais de habla hispana.\n- Africa solo aparece con Egipto y Marruecos: el top de YouTube esta muy concentrado en pocos mercados.'),
    'g6': ('**Esquema de color:** Complementario dividido (rojo, verde y azul a 150 y 210 grados). Son tres paises sin orden. El complementario dividido da tres colores bien separados, distintos a los del triadico, para no confundir paises con categorias.\n\n'
            '**Que muestra:**\n\n- Como se reparten los suscriptores entre categorias dentro de los tres paises con mas canales.\n- El area de cada rectangulo es proporcional a los suscriptores; el texto da el porcentaje dentro de su pais.\n- Al hacer clic en un pais se hace zoom solo en ese pais.\n\n'
            '**Conclusion:**\n\n- En los tres paises, Music y Entertainment suman entre 47% y 49% de los suscriptores.\n- India tiene Education en tercer lugar (10%), algo que no pasa en los otros dos paises.\n- En Brasil, Comedy pesa mas (14%) que en Estados Unidos o India.'),
    'g7': ('**Esquema de color:** Complementario (rojo y verde azulado a 180 grados). Comparamos solo dos grupos, asi que el complementario da el mayor contraste entre ambas lineas. Entertainment mantiene el rojo en todo el notebook.\n\n'
            '**Que muestra:**\n\n- Cuantos canales del top se crearon cada año, para Entertainment y Music.\n- Los marcadores muestran el valor real de cada año y las anotaciones marcan el pico de cada categoria.\n- Solo tomamos canales creados entre 2005 y 2022; hay un registro con año 1970 que es un error de captura.\n\n'
            '**Conclusion:**\n\n- Music crecio primero: el 86% de sus canales se abrio antes de 2015.\n- Entertainment mantuvo nuevos canales hasta 2015 y despues bajo.\n- La caida despues de 2017 no significa que se abran menos canales: los canales nuevos todavia no juntan los mas de 12 M de suscriptores que pide el top.'),
    'g8': ('**Esquema de color:** Monocromatico con resaltado (rojo para el lider, tonos claros y gris para el resto). Queremos que el ojo vaya primero a Estados Unidos, por eso es el unico en rojo intenso. Los demas paises bajan de tono y Otros paises queda en gris.\n\n'
            '**Que muestra:**\n\n- La suma de suscriptores de los canales de cada pais: los 4 primeros y el resto agrupado.\n- En el centro va el total. Un usuario puede seguir a varios canales, asi que es una suma de suscripciones, no de personas.\n\n'
            '**Conclusion:**\n\n- Estados Unidos tiene el 36% de los suscriptores e India el 22%.\n- Brasil y Reino Unido juntos apenas pasan del 11%.\n- Los otros 44 paises suman 30%: hay mercado fuera de los dos lideres, pero muy repartido.'),
    'g9': ('**Esquema de color:** Triadico (los mismos colores de la grafica 3). Repetimos el mismo color para cada categoria que en la dispersion, asi el lector no tiene que aprender una leyenda nueva.\n\n'
            '**Que muestra:**\n\n- La proporcion acumulada de canales (eje Y) que gana hasta cierto monto al año (eje X), para las tres categorias principales.\n- Donde cada curva cruza la linea punteada de 0.5 se lee su mediana. El eje X esta en escala logaritmica.\n- Quitamos 76 canales con ganancia estimada menor a 10 mil USD al año (incluye ceros), porque no tiene sentido para canales de mas de 12 M de suscriptores.\n- Las ganancias son estimaciones de Social Blade, no ingresos reales reportados.\n\n'
            '**Conclusion:**\n\n- La curva de Music va a la derecha de las otras: su mediana es de 4.7 M USD, contra 4.1 M de Entertainment y 3.1 M de People & Blogs.\n- Las tres curvas suben lento al final: unos pocos canales ganan decenas de millones y jalan el promedio hacia arriba.\n- Esto coincide con la grafica 3: Music tiene mas vistas por suscriptor y eso se refleja en mas ingresos.'),
    'g10': ('**Esquema de color:** Divergente (verde azulado, gris al centro y rojo). La correlacion tiene un punto medio con significado (cero). Rojo para relaciones positivas, verde azulado para negativas y gris para cercanas a cero, con rango fijo de -1 a 1.\n\n'
            '**Que muestra:**\n\n- La correlacion de Pearson entre siete variables numericas del dataset.\n- El texto de cada celda da el valor exacto y el color indica si la relacion es positiva o negativa.\n\n'
            '**Conclusion:**\n\n- Suscriptores y vistas totales casi se mueven juntas (0.83).\n- La ganancia estimada depende mas de la actividad reciente: 0.68 con vistas y con suscriptores nuevos del ultimo mes, contra 0.43 con suscriptores totales.\n- El numero de videos casi no se relaciona con nada (0.17 o menos): subir mas videos no garantiza mas vistas ni mas ganancias.'),
}

OPCIONES = [
    {'label': 'Grafica 1. Barras: categorias con mas canales', 'value': 'g1'},
    {'label': 'Grafica 2. Histograma con rug: suscriptores', 'value': 'g2'},
    {'label': 'Grafica 3. Dispersion: suscriptores contra vistas', 'value': 'g3'},
    {'label': 'Grafica 4. Caja: vistas por video segun rango de suscriptores', 'value': 'g4'},
    {'label': 'Grafica 5. Mapa: canales por pais', 'value': 'g5'},
    {'label': 'Grafica 6. Treemap: categorias dentro de los 3 paises principales', 'value': 'g6'},
    {'label': 'Grafica 7. Lineas: canales creados por año', 'value': 'g7'},
    {'label': 'Grafica 8. Dona: suscriptores por pais', 'value': 'g8'},
    {'label': 'Grafica 9. ECDF: ganancia anual estimada por categoria', 'value': 'g9'},
    {'label': 'Grafica 10. Mapa de calor: correlaciones', 'value': 'g10'},
]

# ======================================================== dashboard
app = Dash(__name__)
app.title = 'Dashboard YouTube 2023'

app.layout = html.Div(style={'fontFamily': 'Arial', 'maxWidth': '1100px', 'margin': '0 auto',
                             'padding': '20px', 'color': YT_NEGRO}, children=[
    html.H1('Estadisticas globales de YouTube 2023', style={'color': YT_ROJO, 'marginBottom': '0'}),
    dcc.Markdown('**Integrantes:** Annelise Eleanor Spears y Maria Illoldi  \n'
                 'Dataset: [Global YouTube Statistics 2023 (Kaggle)](https://www.kaggle.com/datasets/nelgiriyewithana/global-youtube-statistics-2023)',
                 style={'color': YT_GRIS_TEXTO}),
    html.Label('Selecciona una grafica:', style={'fontWeight': 'bold'}),
    dcc.Dropdown(id='selector', options=OPCIONES, value='g1', clearable=False),
    html.H3(id='titulo', style={'marginTop': '25px'}),
    dcc.Graph(id='grafica'),
    dcc.Markdown(id='descripcion', style={'backgroundColor': YT_GRIS_FONDO, 'padding': '10px 20px',
                                          'borderLeft': f'5px solid {YT_ROJO}'}),
])


@app.callback(
    Output('grafica', 'figure'),
    Output('titulo', 'children'),
    Output('descripcion', 'children'),
    Input('selector', 'value'),
)
def actualizar(valor):
    fig = GRAFICAS[valor]()
    titulo = [o['label'] for o in OPCIONES if o['value'] == valor][0]
    return fig, titulo, DESCRIPCIONES[valor]


if __name__ == '__main__':
    app.run(debug=True)
