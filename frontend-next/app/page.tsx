'use client';

import { useState } from 'react';
import { Search } from './components/search';
import { SearchResults } from './search-results';
import { ErrorDisplay } from './components/error-display';

export default function Home() {
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState<any>(null);
    const [error, setError] = useState<string | null>(null);

    const handleSubmit = async (data: { url: string | null; description: string | null }) => {
        setLoading(true);
        setError(null);
        setResult(null);

        try {
            const apiUrl = '/api/classify';
            console.log(`Frontend: Attempting to fetch from: ${apiUrl}`);
            const response = await fetch(apiUrl, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data),
            });

            const responseData = await response.json();
            
            if (!response.ok) {
                const errorDetail = responseData.detail || JSON.stringify(responseData) || 'Failed to classify business';
                throw new Error(`Backend error: ${errorDetail}`);
            }

            setResult(responseData);
        } catch (err) {
            setError(err instanceof Error ? err.message : 'An error occurred');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen bg-white">
            <main className="container mx-auto px-4 py-12 max-w-4xl">
                <div className="text-center mb-12">
                    <h1 className="text-3xl font-bold tracking-tight text-gray-900 mb-2">
                        NAICS Code Finder
                    </h1>
                    <p className="text-gray-600">
                        Find the most accurate industry classification for your business
                    </p>
                </div>
                <Search onSubmit={handleSubmit} isLoading={loading} />
                <div className="mt-8">
                    <SearchResults result={result} />
                    <ErrorDisplay error={error} />
                </div>
            </main>
        </div>
    );
} 