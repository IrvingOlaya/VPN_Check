from control_vpn import cargar_hojas_excel
from control_vpn.coordinador import generar_df_rutas_coordinadas


def main():
    dataframes = cargar_hojas_excel()

    df_rutas_coordinadas = generar_df_rutas_coordinadas(
        df_cat_rutas=dataframes["df_cat_rutas"],
        df_cat_documentos=dataframes["df_cat_documentos"]
    )
    columnas_vista = [
    "id_proyecto",
    "id_doc",
    "id_ruta",
    "ruta",
    "tipo_doc",
    "nombre_función_procesadora",
    "estado_coordinación",
    "observación_coordinación",
    ]
    print(df_rutas_coordinadas[columnas_vista])
    
if __name__ == "__main__":
    main()