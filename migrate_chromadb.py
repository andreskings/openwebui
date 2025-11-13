import chromadb
from chromadb.config import Settings
import os

# Rutas de las bases de datos originales
source_dbs = [
    "/home/malezainia1/openwebui/data/chromadb/chroma_trigo_v1",
    "/home/malezainia1/openwebui/data/chromadb/chroma_lentejas_v2",
    "/home/malezainia1/openwebui/data/chromadb/chroma_arroz_v1",
    "/home/malezainia1/openwebui/data/chromadb/chroma_porotos_v1"
]

# Ruta de la base de datos destino
target_db = "/home/malezainia1/openwebui/data/chromadb_unified"

# Crear cliente destino
os.makedirs(target_db, exist_ok=True)
target_client = chromadb.PersistentClient(path=target_db)

print("🔄 Iniciando migración de colecciones...\n")

# Migrar cada base de datos
for source_path in source_dbs:
    if not os.path.exists(source_path):
        print(f"⚠️  Saltando {source_path} (no existe)")
        continue
    
    print(f"📂 Procesando: {source_path}")
    source_client = chromadb.PersistentClient(path=source_path)
    
    # Obtener todas las colecciones
    collections = source_client.list_collections()
    
    for collection in collections:
        col_name = collection.name
        print(f"  📦 Migrando colección: {col_name}")
        
        try:
            # Obtener todos los documentos de la colección origen
            source_col = source_client.get_collection(col_name)
            all_data = source_col.get(include=["documents", "metadatas", "embeddings"])
            
            count = len(all_data['ids'])
            print(f"     → {count} documentos encontrados")
            
            if count == 0:
                print(f"     ⚠️  Colección vacía, saltando")
                continue
            
            # Crear o obtener colección en destino
            try:
                target_col = target_client.get_collection(col_name)
                print(f"     ℹ️  Colección ya existe en destino")
            except:
                target_col = target_client.create_collection(
                    name=col_name,
                    metadata=collection.metadata
                )
                print(f"     ✅ Colección creada en destino")
            
            # Agregar documentos en lotes
            batch_size = 100
            for i in range(0, count, batch_size):
                end_idx = min(i + batch_size, count)
                
                batch_data = {
                    'ids': all_data['ids'][i:end_idx]
                }
                
                # Solo agregar si no es None
                if all_data['documents'] is not None:
                    batch_data['documents'] = all_data['documents'][i:end_idx]
                
                if all_data['metadatas'] is not None:
                    batch_data['metadatas'] = all_data['metadatas'][i:end_idx]
                
                if all_data['embeddings'] is not None:
                    batch_data['embeddings'] = all_data['embeddings'][i:end_idx]
                
                target_col.add(**batch_data)
                print(f"     → Migrados {end_idx}/{count} documentos")
            
            print(f"     ✅ Colección migrada exitosamente\n")
            
        except Exception as e:
            print(f"     ❌ Error migrando {col_name}: {e}\n")
            import traceback
            traceback.print_exc()
            continue

print("\n🎉 Migración completada!")
print(f"\n📊 Resumen de colecciones en destino:")
final_collections = target_client.list_collections()
for col in final_collections:
    print(f"  - {col.name}: {col.count()} documentos")
