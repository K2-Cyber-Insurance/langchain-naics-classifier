import { NextResponse } from 'next/server';

export async function POST(request: Request) {
    try {
        // 1. Get the body from the incoming frontend request
        const body = await request.json();

        // 2. Define the actual backend API URL
        const backendUrl = 'http://localhost:8000/api/classify';

        // 3. Forward the request to the backend
        const backendResponse = await fetch(backendUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Accept': 'application/json', // Important: Tell backend we expect JSON
            },
            body: JSON.stringify(body),
        });

        // 4. Parse the backend response
        const backendData = await backendResponse.json();

        // 5. Check if the backend request was successful
        if (!backendResponse.ok) {
            // If backend returned an error, forward it with the same status code
            return NextResponse.json(
                backendData, // Forward the error details from backend
                { status: backendResponse.status }
            );
        }

        // 6. If successful, return the backend data to the frontend
        return NextResponse.json(backendData);

    } catch (error) {
        console.error("Error in Next.js API route:", error);
        // Handle network errors or other issues calling the backend
        return NextResponse.json(
            { detail: 'Internal Server Error proxying to backend' }, 
            { status: 500 }
        );
    }
} 