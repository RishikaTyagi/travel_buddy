const DB_NAME = 'TravelBuddyDB';
const DB_VERSION = 1;
const STORE_NAME = 'trips';
const MAX_TRIPS = 100;

function openDB() {
    return new Promise((resolve, reject) => {
        const req = indexedDB.open(DB_NAME, DB_VERSION);
        req.onupgradeneeded = (e) => {
            const db = e.target.result;
            if (!db.objectStoreNames.contains(STORE_NAME)) {
                // We'll store trips with an auto-incrementing id
                const store = db.createObjectStore(STORE_NAME, { keyPath: 'id', autoIncrement: true });
                store.createIndex('timestamp', 'timestamp', { unique: false });
            }
        };
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => reject(req.error);
    });
}

window.saveTrip = async function(tripData, params) {
    const db = await openDB();
    
    // Check the count
    const count = await new Promise((resolve, reject) => {
        const tx = db.transaction(STORE_NAME, 'readonly');
        const store = tx.objectStore(STORE_NAME);
        const req = store.count();
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => reject(req.error);
    });
    
    if (count >= MAX_TRIPS) {
        const proceed = confirm(`You have reached the maximum limit of ${MAX_TRIPS} saved trips! Do you want to delete the oldest trip to save this new one? (Click Cancel to keep old trips and stop saving this one)`);
        
        if (!proceed) {
            throw new Error("User cancelled deletion. Please manually delete a past trip to make space.");
        }
        
        // Delete oldest
        await new Promise((resolve, reject) => {
            const tx = db.transaction(STORE_NAME, 'readwrite');
            const store = tx.objectStore(STORE_NAME);
            const index = store.index('timestamp');
            const req = index.openCursor(); // Gets oldest first by default
            req.onsuccess = (e) => {
                const cursor = e.target.result;
                if (cursor) {
                    cursor.delete();
                    resolve();
                } else {
                    resolve();
                }
            };
            req.onerror = () => reject(req.error);
        });
    }
    
    // Save new trip
    const newTrip = {
        timestamp: Date.now(),
        data: tripData,
        params: params,
        city: params.city,
        dateString: new Date().toLocaleDateString()
    };
    
    return new Promise((resolve, reject) => {
        const tx = db.transaction(STORE_NAME, 'readwrite');
        const store = tx.objectStore(STORE_NAME);
        const req = store.add(newTrip);
        req.onsuccess = () => resolve();
        req.onerror = () => reject(req.error);
    });
}

window.getAllTrips = async function() {
    const db = await openDB();
    return new Promise((resolve, reject) => {
        const tx = db.transaction(STORE_NAME, 'readonly');
        const store = tx.objectStore(STORE_NAME);
        const index = store.index('timestamp');
        const req = index.getAll();
        req.onsuccess = () => {
            // Sort descending (newest first)
            const trips = req.result.sort((a,b) => b.timestamp - a.timestamp);
            resolve(trips);
        };
        req.onerror = () => reject(req.error);
    });
}

window.deleteTrip = async function(id) {
    const db = await openDB();
    return new Promise((resolve, reject) => {
        const tx = db.transaction(STORE_NAME, 'readwrite');
        const store = tx.objectStore(STORE_NAME);
        const req = store.delete(Number(id));
        req.onsuccess = () => resolve();
        req.onerror = () => reject(req.error);
    });
}

window.getTrip = async function(id) {
    const db = await openDB();
    return new Promise((resolve, reject) => {
        const tx = db.transaction(STORE_NAME, 'readonly');
        const store = tx.objectStore(STORE_NAME);
        const req = store.get(Number(id));
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => reject(req.error);
    });
}
