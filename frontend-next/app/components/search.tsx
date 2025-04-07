"use client"

import { useState, ChangeEvent } from "react"
import { Button } from "../../components/ui/button"
import { Input } from "../../components/ui/input"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "../../components/ui/tabs"

interface SearchProps {
    onSubmit: (data: { url: string | null; description: string | null }) => Promise<void>
    isLoading: boolean
}

export function Search({ onSubmit, isLoading }: SearchProps) {
    const [url, setUrl] = useState("")
    const [description, setDescription] = useState("")
    const [activeTab, setActiveTab] = useState("description")

    const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
        e.preventDefault()
        const dataToSubmit = {
            url: activeTab === 'url' ? url : null,
            description: activeTab === 'description' ? description : null
        };
        if (activeTab === 'url' && !url) {
             alert("Please enter a URL.");
             return;
        }
        if (activeTab === 'description' && !description) {
             alert("Please enter a description.");
             return;
        }
        await onSubmit(dataToSubmit);
    }

    return (
        <div className="mb-8">
            <form onSubmit={handleSubmit}>
                <div className="mb-4 flex justify-center">
                    <Tabs 
                        defaultValue="description"
                        value={activeTab} 
                        onValueChange={setActiveTab}
                        className="w-full max-w-md"
                    >
                        <TabsList className="grid w-full grid-cols-2 bg-gray-100 p-1 rounded-lg">
                            <TabsTrigger 
                                value="description" 
                                className="flex items-center justify-center gap-2 rounded-md py-2 data-[state=active]:bg-white data-[state=active]:shadow-sm data-[state=inactive]:bg-transparent data-[state=inactive]:text-gray-500"
                            >
                                <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                                    <polyline points="14 2 14 8 20 8"/>
                                    <line x1="16" y1="13" x2="8" y2="13"/>
                                    <line x1="16" y1="17" x2="8" y2="17"/>
                                    <line x1="10" y1="9" x2="8" y2="9"/>
                                </svg>
                                <span>Business Description</span>
                            </TabsTrigger>
                            <TabsTrigger 
                                value="url" 
                                className="flex items-center justify-center gap-2 rounded-md py-2 data-[state=active]:bg-white data-[state=active]:shadow-sm data-[state=inactive]:bg-transparent data-[state=inactive]:text-gray-500"
                            >
                                <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                                    <circle cx="12" cy="12" r="10"/>
                                    <line x1="2" y1="12" x2="22" y2="12"/>
                                    <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>
                                </svg>
                                <span>Website URL</span>
                            </TabsTrigger>
                        </TabsList>

                        <div className="mt-4 flex flex-col sm:flex-row gap-3 items-start">
                            <div className="flex-1">
                                <TabsContent value="description" className="mt-0">
                                    <Input
                                        id="description-input"
                                        placeholder="We grow and sell potted plants and trees directly to customers"
                                        value={description}
                                        onChange={(e: ChangeEvent<HTMLInputElement>) => setDescription(e.target.value)}
                                        className="w-full border border-gray-300 py-2.5 px-4 text-base rounded-lg"
                                    />
                                </TabsContent>
                                <TabsContent value="url" className="mt-0">
                                    <Input
                                        id="url-input"
                                        type="url"
                                        placeholder="https://example.com"
                                        value={url}
                                        onChange={(e: ChangeEvent<HTMLInputElement>) => setUrl(e.target.value)}
                                        className="w-full border border-gray-300 py-2.5 px-4 text-base rounded-lg"
                                    />
                                </TabsContent>
                            </div>
                            <Button 
                                type="submit" 
                                className="bg-gray-900 hover:bg-gray-800 text-white py-2.5 px-6 text-base font-medium rounded-lg w-full sm:w-auto sm:self-stretch"
                                disabled={isLoading}
                            >
                                Submit
                            </Button>
                        </div>
                    </Tabs>
                </div>

                {activeTab === 'url' && (
                    <p className="mt-2 text-sm text-gray-500 text-center">
                        We'll analyze your website content to determine the most appropriate NAICS code.
                    </p>
                )}
            </form>
        </div>
    )
}

