"""
SQLite Database Helper Module for ML Service
"""

import io
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any

import torch

# Database path - relative to this file's location
DB_PATH = Path(__file__).parent / "ml_data.db"


def init_db():
    """
    Initialize the database schema if tables don't exist.
    Called on application startup to ensure DB is ready.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create all tables
    cursor.executescript('''
        -- Species table
        CREATE TABLE IF NOT EXISTS species (
            species_id TEXT PRIMARY KEY,
            species_name TEXT NOT NULL,
            is_original BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_species_name ON species(species_name);
        
        -- Prototypes table
        CREATE TABLE IF NOT EXISTS prototypes (
            species_id TEXT PRIMARY KEY,
            prototype_vector BLOB NOT NULL,
            threshold REAL NOT NULL DEFAULT 0.3,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (species_id) REFERENCES species(species_id) ON DELETE CASCADE
        );
        
        -- Model versions table (v2 schema - supports unlimited versions)
        CREATE TABLE IF NOT EXISTS model_versions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            version_number INTEGER UNIQUE,
            version_type TEXT,
            checkpoint_path TEXT,
            status TEXT DEFAULT 'candidate',
            parent_version_id INTEGER,
            num_fc_classes INTEGER DEFAULT 1081,
            num_prototypes INTEGER DEFAULT 0,
            total_species INTEGER DEFAULT 1081,
            is_active BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            training_accuracy REAL,
            validation_accuracy REAL,
            test_accuracy REAL,
            deployment_status TEXT DEFAULT 'not_deployed',
            trained_from TEXT,
            training_batch_id INTEGER,
            trained_by TEXT,
            last_activated_at TIMESTAMP,
            FOREIGN KEY (parent_version_id) REFERENCES model_versions(id)
        );
        
        -- Training history table
        CREATE TABLE IF NOT EXISTS training_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            species_id TEXT NOT NULL,
            folder_name TEXT,
            num_images INTEGER,
            positive_recall REAL,
            negative_rejection REAL,
            overall_accuracy REAL,
            threshold REAL,
            base_model TEXT,
            trained_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            accepted_at TIMESTAMP,
            FOREIGN KEY (species_id) REFERENCES species(species_id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_training_history_species ON training_history(species_id);
        CREATE INDEX IF NOT EXISTS idx_training_history_accepted ON training_history(accepted_at);
        
        -- Migrations table
        CREATE TABLE IF NOT EXISTS migrations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            migration_name TEXT UNIQUE NOT NULL,
            applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Training images table
        CREATE TABLE IF NOT EXISTS training_images (
            image_id INTEGER PRIMARY KEY AUTOINCREMENT,
            species_id TEXT,
            filename TEXT NOT NULL,
            gcs_path TEXT NOT NULL,
            uploaded_by TEXT,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_used_for_training BOOLEAN DEFAULT 0,
            FOREIGN KEY (species_id) REFERENCES species(species_id) ON DELETE SET NULL
        );
        CREATE INDEX IF NOT EXISTS idx_training_images_species_id ON training_images(species_id);
        CREATE INDEX IF NOT EXISTS idx_training_images_gcs_path ON training_images(gcs_path);
        CREATE INDEX IF NOT EXISTS idx_training_images_used_for_training ON training_images(is_used_for_training);
        
        -- Data splits table
        CREATE TABLE IF NOT EXISTS data_splits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            image_id INTEGER NOT NULL,
            split_type TEXT NOT NULL CHECK(split_type IN ('train', 'validation', 'test', 'holdout')),
            assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            training_run_id INTEGER,
            FOREIGN KEY (image_id) REFERENCES training_images(image_id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_data_splits_image_id ON data_splits(image_id);
        CREATE INDEX IF NOT EXISTS idx_data_splits_split_type ON data_splits(split_type);
        CREATE INDEX IF NOT EXISTS idx_data_splits_training_run_id ON data_splits(training_run_id);
        
        -- User corrections table
        CREATE TABLE IF NOT EXISTS user_corrections (
            correction_id INTEGER PRIMARY KEY AUTOINCREMENT,
            prediction_id TEXT NOT NULL,
            corrected_species TEXT NOT NULL,
            corrected_by TEXT NOT NULL,
            corrected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            used_in_retraining BOOLEAN DEFAULT 0,
            FOREIGN KEY (corrected_species) REFERENCES species(species_id) ON DELETE RESTRICT
        );
        CREATE INDEX IF NOT EXISTS idx_user_corrections_prediction_id ON user_corrections(prediction_id);
        CREATE INDEX IF NOT EXISTS idx_user_corrections_corrected_species ON user_corrections(corrected_species);
        CREATE INDEX IF NOT EXISTS idx_user_corrections_used_in_retraining ON user_corrections(used_in_retraining);
        
        -- Model performance table (keyed by version_number for v2)
        CREATE TABLE IF NOT EXISTS model_performance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            version_number INTEGER,
            version_type TEXT,
            accuracy FLOAT NOT NULL,
            precision FLOAT NOT NULL,
            recall FLOAT NOT NULL,
            f1_score FLOAT NOT NULL,
            test_size INTEGER NOT NULL,
            evaluated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    ''')
    
    conn.commit()
    
    # Run migrations for existing databases
    _run_migrations(conn)
    
    # Create indexes AFTER migrations (so columns exist)
    try:
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_model_versions_status ON model_versions(status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_model_versions_version_number ON model_versions(version_number)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_model_performance_version ON model_performance(version_number)")
        conn.commit()
    except sqlite3.OperationalError as e:
        print(f"Warning: Could not create indexes: {e}")
    
    conn.close()
    print("Database initialized successfully")


def _run_migrations(conn):
    """Run database migrations for schema updates."""
    cursor = conn.cursor()
    
    # Check if we need to migrate from old schema
    cursor.execute("PRAGMA table_info(model_versions)")
    columns = {row[1] for row in cursor.fetchall()}
    
    if 'version_number' not in columns:
        print("Migrating model_versions table to v2 schema...")
        
        # Add new columns
        try:
            cursor.execute("ALTER TABLE model_versions ADD COLUMN version_number INTEGER")
        except sqlite3.OperationalError:
            pass
        
        try:
            cursor.execute("ALTER TABLE model_versions ADD COLUMN status TEXT DEFAULT 'candidate'")
        except sqlite3.OperationalError:
            pass
        
        try:
            cursor.execute("ALTER TABLE model_versions ADD COLUMN parent_version_id INTEGER")
        except sqlite3.OperationalError:
            pass
        
        # Migrate existing data
        cursor.execute("UPDATE model_versions SET version_number = 1, status = 'production' WHERE version_type = 'original'")
        cursor.execute("UPDATE model_versions SET version_number = 2, status = 'production' WHERE version_type = 'accepted'")
        cursor.execute("UPDATE model_versions SET version_number = 3, status = 'candidate' WHERE version_type = 'experimental'")
        
        conn.commit()
        print("Migration complete")
    
    # Migrate model_performance table
    cursor.execute("PRAGMA table_info(model_performance)")
    perf_columns = {row[1] for row in cursor.fetchall()}
    
    if 'version_number' not in perf_columns:
        print("Migrating model_performance table...")
        try:
            cursor.execute("ALTER TABLE model_performance ADD COLUMN version_number INTEGER")
        except sqlite3.OperationalError:
            pass
        
        try:
            cursor.execute("ALTER TABLE model_performance ADD COLUMN id INTEGER")
        except sqlite3.OperationalError:
            pass
        
        # Map old version_type to version_number
        cursor.execute("""
            UPDATE model_performance SET version_number = 
                CASE version_type 
                    WHEN 'original' THEN 1 
                    WHEN 'accepted' THEN 2 
                    WHEN 'experimental' THEN 3 
                    ELSE NULL 
                END
        """)
        conn.commit()
        print("Performance table migration complete")


@contextmanager
def get_connection():
    """
    Context manager for database connections.
    Ensures connections are properly closed after use.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
    finally:
        conn.close()


def serialize_tensor(tensor: torch.Tensor) -> bytes:
    """Serialize a PyTorch tensor to bytes for SQLite storage."""
    buffer = io.BytesIO()
    torch.save(tensor, buffer)
    return buffer.getvalue()


def deserialize_tensor(data: bytes) -> torch.Tensor:
    """Deserialize bytes back to a PyTorch tensor."""
    buffer = io.BytesIO(data)
    return torch.load(buffer, map_location='cpu', weights_only=False)

def get_species_mapping() -> Dict[str, str]:
    """
    Load species ID to name mapping from database.
    """
    with get_connection() as conn:
        cursor = conn.execute('SELECT species_id, species_name FROM species')
        return {row['species_id']: row['species_name'] for row in cursor}


def get_species_ids(original_only: bool = False) -> List[str]:
    """
    Get list of all species IDs.
    """
    with get_connection() as conn:
        if original_only:
            cursor = conn.execute(
                'SELECT species_id FROM species WHERE is_original = 1'
            )
        else:
            cursor = conn.execute('SELECT species_id FROM species')
        
        ids = [row['species_id'] for row in cursor]
        return sorted(ids, key=lambda x: int(x))


def add_species(species_id: str, species_name: str, is_original: bool = False) -> bool:
    """
    Add a new species to the database.
    """
    with get_connection() as conn:
        try:
            conn.execute(
                'INSERT INTO species (species_id, species_name, is_original) VALUES (?, ?, ?)',
                (species_id, species_name, is_original)
            )
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False


def get_species_count() -> Dict[str, int]:
    """Get count of species by type."""
    with get_connection() as conn:
        cursor = conn.execute('''
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN is_original = 1 THEN 1 ELSE 0 END) as original,
                SUM(CASE WHEN is_original = 0 THEN 1 ELSE 0 END) as added
            FROM species
        ''')
        row = cursor.fetchone()
        return {
            'total': row['total'] or 0,
            'original': row['original'] or 0,
            'added': row['added'] or 0
        }


def get_active_checkpoint_path() -> Optional[str]:
    """
    Get the checkpoint_path for the currently active model version.
    Returns None if no active model found.
    """
    with get_connection() as conn:
        cursor = conn.execute('''
            SELECT checkpoint_path 
            FROM model_versions 
            WHERE is_active = 1 
            LIMIT 1
        ''')
        row = cursor.fetchone()
        return row['checkpoint_path'] if row else None


def add_prototype(species_id: str, prototype: torch.Tensor, threshold: float) -> bool:
    """
    Add or update a prototype for a species.
    """
    with get_connection() as conn:
        conn.execute('''
            INSERT OR REPLACE INTO prototypes (species_id, prototype_vector, threshold, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        ''', (species_id, serialize_tensor(prototype), threshold))
        conn.commit()
        return True


def get_prototype_count() -> int:
    """Get total number of prototypes."""
    with get_connection() as conn:
        cursor = conn.execute('SELECT COUNT(*) FROM prototypes')
        return cursor.fetchone()[0]

def update_model_version(
    version_type: str,
    num_fc_classes: Optional[int] = None,
    num_prototypes: Optional[int] = None,
    total_species: Optional[int] = None,
    checkpoint_path: Optional[str] = None
) -> bool:
    """Update model version metadata."""
    with get_connection() as conn:
        updates = []
        values = []
        
        if num_fc_classes is not None:
            updates.append('num_fc_classes = ?')
            values.append(num_fc_classes)
        if num_prototypes is not None:
            updates.append('num_prototypes = ?')
            values.append(num_prototypes)
        if total_species is not None:
            updates.append('total_species = ?')
            values.append(total_species)
        if checkpoint_path is not None:
            updates.append('checkpoint_path = ?')
            values.append(checkpoint_path)
        
        if not updates:
            return False
        
        updates.append('updated_at = CURRENT_TIMESTAMP')
        values.append(version_type)
        
        conn.execute(
            f'UPDATE model_versions SET {", ".join(updates)} WHERE version_type = ?',
            values
        )
        conn.commit()
        return True

def add_training_record(
    species_id: str,
    folder_name: str,
    num_images: int,
    positive_recall: float,
    negative_rejection: float,
    overall_accuracy: float,
    threshold: float,
    base_model: str
) -> int:
    """
    Record a training session for a new species.
    """
    with get_connection() as conn:
        cursor = conn.execute('''
            INSERT INTO training_history (
                species_id, folder_name, num_images, positive_recall,
                negative_rejection, overall_accuracy, threshold, base_model
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (species_id, folder_name, num_images, positive_recall,
              negative_rejection, overall_accuracy, threshold, base_model))
        conn.commit()
        return cursor.lastrowid


def mark_species_accepted(species_id: str) -> bool:
    """Mark a species as accepted (promoted to production)."""
    with get_connection() as conn:
        cursor = conn.execute('''
            UPDATE training_history 
            SET accepted_at = CURRENT_TIMESTAMP 
            WHERE species_id = ? AND accepted_at IS NULL
        ''', (species_id,))
        conn.commit()
        return cursor.rowcount > 0


def get_database_stats() -> Dict[str, Any]:
    """Get overall database statistics."""
    species_count = get_species_count()
    prototype_count = get_prototype_count()
    
    return {
        'species': species_count,
        'prototypes': prototype_count,
        'database_path': str(DB_PATH),
        'database_exists': DB_PATH.exists()
    }


# Model Functions 

def get_model_checkpoint_path(version_type: str) -> Optional[str]:
    """
    Get the GCS checkpoint path for a model version.
    
    Args:
        version_type: One of 'original', 'accepted', 'experimental'
    
    Returns:
        GCS blob path (e.g., 'models/resnet50_original.tar') or None
    """
    with get_connection() as conn:
        cursor = conn.execute(
            'SELECT checkpoint_path FROM model_versions WHERE version_type = ?',
            (version_type,)
        )
        row = cursor.fetchone()
        if row and row['checkpoint_path']:
            return row['checkpoint_path']
        return None


def set_model_checkpoint_path(version_type: str, checkpoint_path: str) -> bool:
    """
    Set the GCS checkpoint path for a model version.
    
    Args:
        version_type: One of 'original', 'accepted', 'experimental'
        checkpoint_path: GCS blob path (e.g., 'models/resnet50_experimental.tar')
    
    Returns:
        True if updated successfully
    """
    with get_connection() as conn:
        cursor = conn.execute('''
            UPDATE model_versions 
            SET checkpoint_path = ?, updated_at = CURRENT_TIMESTAMP
            WHERE version_type = ?
        ''', (checkpoint_path, version_type))
        conn.commit()
        return cursor.rowcount > 0


# Model Performance Functions (v2 - supports version numbers)

def save_model_performance(
    version_type: str = None,
    accuracy: float = 0.0,
    precision: float = 0.0,
    recall: float = 0.0,
    f1_score: float = 0.0,
    test_size: int = 0,
    version_number: int = None
) -> bool:
    """Save performance metrics for a model version."""
    with get_connection() as conn:
        # If version_number not provided, try to look it up from version_type
        if version_number is None and version_type:
            cursor = conn.execute(
                "SELECT version_number FROM model_versions WHERE version_type = ?",
                (version_type,)
            )
            row = cursor.fetchone()
            version_number = row['version_number'] if row else None
        
        cursor = conn.execute('''
            INSERT INTO model_performance (
                version_number, version_type, accuracy, precision, recall, f1_score, 
                test_size, evaluated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ''', (version_number, version_type, accuracy, precision, recall, f1_score, test_size))
        conn.commit()
        print(f"[DB] Saved performance metrics for v{version_number}: accuracy={accuracy:.4f}, f1={f1_score:.4f}")
        return cursor.rowcount > 0


def get_model_performance(version_type: str = None, version_number: int = None) -> Optional[Dict[str, Any]]:
    """Get performance metrics for a model version."""
    with get_connection() as conn:
        if version_number:
            cursor = conn.execute('''
                SELECT accuracy, precision, recall, f1_score, test_size, evaluated_at, version_number
                FROM model_performance 
                WHERE version_number = ?
                ORDER BY evaluated_at DESC LIMIT 1
            ''', (version_number,))
        else:
            cursor = conn.execute('''
                SELECT accuracy, precision, recall, f1_score, test_size, evaluated_at, version_number
                FROM model_performance 
                WHERE version_type = ?
                ORDER BY evaluated_at DESC LIMIT 1
            ''', (version_type,))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_all_performance_metrics() -> Dict[int, Dict[str, Any]]:
    """Get all performance metrics keyed by version_number."""
    with get_connection() as conn:
        cursor = conn.execute('''
            SELECT version_number, version_type, accuracy, precision, recall, f1_score, 
                   test_size, evaluated_at
            FROM model_performance
            ORDER BY version_number DESC
        ''')
        result = {}
        for row in cursor:
            vn = row['version_number'] or row['version_type']
            result[vn] = {
                'version_number': row['version_number'],
                'version_type': row['version_type'],
                'accuracy': row['accuracy'],
                'precision': row['precision'],
                'recall': row['recall'],
                'f1_score': row['f1_score'],
                'test_size': row['test_size'],
                'evaluated_at': row['evaluated_at']
            }
        return result


# ============================================================================
# VERSION MANAGEMENT FUNCTIONS (v2)
# ============================================================================

def get_next_version_number() -> int:
    """Get the next available version number."""
    with get_connection() as conn:
        cursor = conn.execute("SELECT MAX(version_number) FROM model_versions")
        max_version = cursor.fetchone()[0]
        return (max_version or 0) + 1


def get_production_version() -> Optional[Dict[str, Any]]:
    """Get the current production (active) model version."""
    with get_connection() as conn:
        cursor = conn.execute('''
            SELECT id, version_number, version_type, checkpoint_path, status, 
                   parent_version_id, num_prototypes, total_species, created_at
            FROM model_versions 
            WHERE is_active = 1
            LIMIT 1
        ''')
        row = cursor.fetchone()
        return dict(row) if row else None


def get_version_by_number(version_number: int) -> Optional[Dict[str, Any]]:
    """Get a model version by its version number."""
    with get_connection() as conn:
        cursor = conn.execute('''
            SELECT id, version_number, version_type, checkpoint_path, status,
                   parent_version_id, num_prototypes, total_species, created_at, is_active
            FROM model_versions 
            WHERE version_number = ?
        ''', (version_number,))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_all_versions() -> List[Dict[str, Any]]:
    """Get all model versions ordered by version number descending."""
    with get_connection() as conn:
        cursor = conn.execute('''
            SELECT mv.id, mv.version_number, mv.version_type, mv.checkpoint_path, 
                   mv.status, mv.parent_version_id, mv.num_prototypes, mv.total_species, 
                   mv.created_at, mv.is_active,
                   mp.accuracy, mp.f1_score
            FROM model_versions mv
            LEFT JOIN model_performance mp ON mv.version_number = mp.version_number
            ORDER BY mv.version_number DESC
        ''')
        return [dict(row) for row in cursor.fetchall()]


def create_new_version(
    parent_version_id: int = None,
    checkpoint_path: str = None,
    num_prototypes: int = 0,
    total_species: int = 1081,
    status: str = 'candidate'
) -> Dict[str, Any]:
    """
    Create a new model version.
    Returns the new version info including version_number.
    """
    version_number = get_next_version_number()
    version_type = f"v{version_number}"
    
    with get_connection() as conn:
        cursor = conn.execute('''
            INSERT INTO model_versions (
                version_number, version_type, checkpoint_path, status,
                parent_version_id, num_prototypes, total_species, is_active
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 0)
        ''', (version_number, version_type, checkpoint_path, status, 
              parent_version_id, num_prototypes, total_species))
        conn.commit()
        
        version_id = cursor.lastrowid
        print(f"[DB] Created new model version: v{version_number} (id={version_id})")
        
        return {
            'id': version_id,
            'version_number': version_number,
            'version_type': version_type,
            'checkpoint_path': checkpoint_path,
            'status': status,
            'parent_version_id': parent_version_id
        }


def set_version_checkpoint(version_number: int, checkpoint_path: str) -> bool:
    """Set the checkpoint path for a specific version."""
    with get_connection() as conn:
        cursor = conn.execute('''
            UPDATE model_versions 
            SET checkpoint_path = ?, updated_at = CURRENT_TIMESTAMP
            WHERE version_number = ?
        ''', (checkpoint_path, version_number))
        conn.commit()
        return cursor.rowcount > 0


def activate_version(version_number: int) -> bool:
    """Activate a specific version (make it production)."""
    with get_connection() as conn:
        # Deactivate all versions
        conn.execute("UPDATE model_versions SET is_active = 0, status = 'archived' WHERE is_active = 1")
        
        # Activate the specified version
        cursor = conn.execute('''
            UPDATE model_versions 
            SET is_active = 1, status = 'production', last_activated_at = CURRENT_TIMESTAMP
            WHERE version_number = ?
        ''', (version_number,))
        conn.commit()
        
        print(f"[DB] Activated version v{version_number}")
        return cursor.rowcount > 0


def update_version_status(version_number: int, status: str) -> bool:
    """Update the status of a version."""
    with get_connection() as conn:
        cursor = conn.execute('''
            UPDATE model_versions 
            SET status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE version_number = ?
        ''', (status, version_number))
        conn.commit()
        return cursor.rowcount > 0


def update_activation_timestamp(version_type: str) -> bool:
    """Update the last_activated_at timestamp for a model version."""
    with get_connection() as conn:
        try:
            conn.execute('''
                ALTER TABLE model_versions 
                ADD COLUMN last_activated_at TIMESTAMP
            ''')
            conn.commit()
        except sqlite3.OperationalError:
            pass
        
        cursor = conn.execute('''
            UPDATE model_versions 
            SET last_activated_at = CURRENT_TIMESTAMP
            WHERE version_type = ?
        ''', (version_type,))
        conn.commit()
        return cursor.rowcount > 0


def get_previous_active_model() -> Optional[Dict[str, Any]]:
    """Get the previously activated model based on last_activated_at timestamp."""
    with get_connection() as conn:
        try:
            conn.execute('''
                ALTER TABLE model_versions 
                ADD COLUMN last_activated_at TIMESTAMP
            ''')
            conn.commit()
        except sqlite3.OperationalError:
            pass
        
        cursor = conn.execute('''
            SELECT id, version_type, checkpoint_path, last_activated_at
            FROM model_versions
            WHERE is_active = 0 AND last_activated_at IS NOT NULL
            ORDER BY last_activated_at DESC
            LIMIT 1
        ''')
        row = cursor.fetchone()
        return dict(row) if row else None


def checkpoint_exists_in_db(version_type: str) -> Tuple[bool, Optional[str]]:
    """Check if a model version has a valid checkpoint_path set."""
    with get_connection() as conn:
        cursor = conn.execute('''
            SELECT checkpoint_path 
            FROM model_versions 
            WHERE version_type = ?
        ''', (version_type,))
        row = cursor.fetchone()
        if row and row['checkpoint_path']:
            return (True, row['checkpoint_path'])
        return (False, None)


# Training Images Functions

def get_pending_training_images() -> List[Dict]:
    """
    Get training images that haven't been used for training yet.
    Groups by species for efficient processing.
    """
    with get_connection() as conn:
        cursor = conn.execute('''
            SELECT s.species_id, s.species_name, ti.gcs_path, ti.image_id
            FROM training_images ti
            JOIN species s ON ti.species_id = s.species_id
            WHERE ti.is_used_for_training = 0
            ORDER BY s.species_id, ti.image_id
        ''')
        
        species_data = {}
        for row in cursor:
            sid = row['species_id']
            if sid not in species_data:
                species_data[sid] = {
                    'species_id': sid,
                    'species_name': row['species_name'],
                    'gcs_paths': [],
                    'image_ids': []
                }
            species_data[sid]['gcs_paths'].append(row['gcs_path'])
            species_data[sid]['image_ids'].append(row['image_id'])
        
        return list(species_data.values())


def mark_images_as_used(image_ids: List[int]) -> int:
    """Mark training images as used after training."""
    if not image_ids:
        return 0
    
    with get_connection() as conn:
        placeholders = ','.join('?' * len(image_ids))
        cursor = conn.execute(f'''
            UPDATE training_images 
            SET is_used_for_training = 1
            WHERE image_id IN ({placeholders})
        ''', image_ids)
        conn.commit()
        return cursor.rowcount


def get_training_images_count() -> Dict[str, int]:
    """Get count of training images by status."""
    with get_connection() as conn:
        cursor = conn.execute('''
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN is_used_for_training = 0 THEN 1 ELSE 0 END) as pending,
                SUM(CASE WHEN is_used_for_training = 1 THEN 1 ELSE 0 END) as used
            FROM training_images
        ''')
        row = cursor.fetchone()
        return {
            'total': row['total'] or 0,
            'pending': row['pending'] or 0,
            'used': row['used'] or 0
        }


if __name__ == "__main__":
    print("Database Helper Module")
    print("=" * 50)
    
    if DB_PATH.exists():
        stats = get_database_stats()
        print(f"Database: {stats['database_path']}")
        print(f"Species: {stats['species']}")
        print(f"Prototypes: {stats['prototypes']}")
    else:
        print(f"Database not found at {DB_PATH}")
        print("Database should be committed to GitLab. Pull the repository to get it.")

