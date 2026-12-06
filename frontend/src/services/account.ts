import { apiUrl } from './apiBase';

export interface AccountResponse {
    username: string;
}

export async function signIn(username: string, password: string) {
    const controller = new AbortController();

    try {
        const res = await fetch(apiUrl(`/api/account/authenticate?username=${username}&password=${password}`), { signal: controller.signal})
        let body = await res.json();
        if (!res.ok) {
            throw new Error(`Unable to authenticate: ${body["error"]}.`);
        }
        if (!body) {
            throw new Error('Unexpected response from the server.');
        }
        return body as AccountResponse;
    } catch (err) {
        return err instanceof Error ? err.message : 'An unexpected error has occured.'
    }
}

export async function createAccount(username: string, password: string) {
    const controller = new AbortController();
    try {
        const res = await fetch(apiUrl(`/api/account/create_account?username=${username}&password=${password}`), {signal: controller.signal});
        let body = await res.json();

        if (!res.ok) {
            throw new Error(`Unable to create account: ${body["error"]}.`);
        }   

        if(!body) {
            throw new Error('Unexpected response from the server.')
        }

        return body["message"];
    } catch(err) {
        return err instanceof Error ? err.message : 'An unexpected error has occured.'
    }
}