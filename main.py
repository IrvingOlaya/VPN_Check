from control_vpn.importar_excel import cargar_hojas_excel
from control_vpn.coordinador import generar_df_rutas_coordinadas
from control_vpn.ejecucion import ejecutar_procesadores
from control_vpn.exportar_excel import guardar_resultados_excel


def main():
    # 1. Cargar hojas del Excel de configuración
    dataframes_excel = cargar_hojas_excel()

    # 2. Generar las rutas coordinadas
    df_rutas_coordinadas = generar_df_rutas_coordinadas(
        df_cat_rutas=dataframes_excel["df_cat_rutas"],
        df_cat_documentos=dataframes_excel["df_cat_documentos"]
    )

    # 3. Ejecutar los procesadores asignados
    dataframes_resultantes = ejecutar_procesadores(
        df_rutas_coordinadas
    )

    # 4. Exportar los DataFrames obtenidos
    ruta_reporte = guardar_resultados_excel(
        dataframes_resultantes
    )

    print(
        f"Reporte exportado correctamente en:\n{ruta_reporte}"
    )


if __name__ == "__main__":
    main()
